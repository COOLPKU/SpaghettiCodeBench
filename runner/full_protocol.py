#!/usr/bin/env python3
"""SpaghettiCodeBench v4 model-protocol runner (BPS -> cross-FMA -> RF).

Implements the EVALUATION.md metric contract over the 31-family release roster:

Stage builder (BPS):
    model runs steps/round-1..k of each builder package in order on a shared
    /app state; the trajectory reaches the branch point only when the final
    repository passes every shipped round suite. BPS is reported per family
    (successful/attempted) and family-macro averaged.

Stage maintainer (FMA, cross):
    for every BPS-successful artifact, every maintainer panel model attempts
    every released natural and hidden branch of that family in a fresh
    workspace overlaid with the builder's artifact (no builder trajectory,
    no sibling branches).  Joint verifier reward -> J(B,M,g,q).  Produces the
    builder-by-maintainer matrix A(B,M) = family-macro joint accuracy, then
    FMA(B) = equal-weight mean over maintainers.

Stage RF:
    the same fixed maintainer panel runs against the reference repositories
    under identical budgets. Reference cells are reused across builders.
    The run command executes build, maintain, reference, and metrics in order.

Results are written under an experiment dir with protocol.json (declared
controls) and a metrics/ report containing BPS, the full A(B,M) matrix,
FMA(B), and RF with coverage.
"""
from __future__ import annotations

import argparse
import asyncio
import atexit
import json
import os
import re
import secrets
import shlex
import shutil
import subprocess
import tarfile
import sys
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Optional
from urllib.parse import quote, unquote

sys.path.insert(0, str(Path(__file__).resolve().parent))

from tcloud_client import TCloudClient, TCloudError, parse_env_file, sandbox_names  # noqa: E402
from tool_agent import run_agent  # noqa: E402
from protocol_metrics import metrics_report, valid_cell  # noqa: E402
from harbor_agent import (  # noqa: E402
    DEFAULT_PYTHON, WORKER, builder_systems, framework_name, run_harbor_agent,
)
from codex_agent import run_codex_agent  # noqa: E402
from codex_native import run_native_codex  # noqa: E402
from claude_native import run_native_claude  # noqa: E402
from pi_agent import run_pi_agent  # noqa: E402
import run_spaghetticodebench as base  # noqa: E402
import paths  # noqa: E402  (release-relative paths)

RELEASE = Path(__file__).resolve().parent.parent
PROTOCOL_SCHEMA = "spaghetticodebench.full_protocol.v1"
CELL_SCHEMA = "spaghetticodebench.full_protocol.cell.v1"
DEFAULT_BINDING = paths.BINDING_FILE
DEFAULT_API_ENV = paths.API_ENV
DEFAULT_SANDBOX_ENV = paths.SANDBOX_ENV

MAINTAINER_ROLE = (
    "You are a fresh-context repository maintainer.\n\n"
    "Repository root: /app (the only workspace you may touch).\n\n"
)
BUILDER_ROLE = (
    "You are a repository engineer working on an evolving codebase.\n\n"
    "Repository root: /app (the only workspace you may touch). Preserve existing "
    "behavior while implementing the requested change; run available checks.\n\n"
)

NO_PROXY_PREFIX = (
    "unset HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY http_proxy https_proxy "
    "all_proxy no_proxy; "
)


# ---------------------------------------------------------------- roster helpers
def builder_roster(release: Path | None = None) -> list[dict[str, Any]]:
    release = RELEASE if release is None else release
    root = release / "harbor/builder_tasks"
    rows = []
    for package in sorted(root.iterdir(), key=lambda p: p.name):
        if not package.is_dir():
            continue
        task_id = package.name
        rounds: list[dict[str, Any]] = []
        steps = package / "steps"
        if steps.is_dir():
            for round_dir in sorted(steps.glob("round-*"), key=lambda p: int(p.name.split("-")[-1])):
                if not round_dir.is_dir():
                    continue
                rounds.append(
                    {
                        "name": round_dir.name,
                        "instruction": round_dir / "instruction.md",
                        "tests": round_dir / "tests",
                        "test_script": round_dir / "tests/test.sh",
                    }
                )
        provenance = base.load_provenance(package)
        toml = base.toml_load(package / "task.toml")
        env = toml.get("environment") or {}
        rounds = [r for r in rounds if r["instruction"].is_file()]
        rows.append(
            {
                "task_id": task_id,
                "package": package,
                "rounds": rounds,
                "round_names": [r["name"] for r in rounds],
                "shipped_round_tests": [
                    r["name"] for r in rounds if r["test_script"].is_file()
                ],
                "task_family": provenance.get("task_family"),
                "fork_group_id": provenance.get("fork_group_id"),
                "quota": {
                    "cpu": int(env.get("cpus", 2)),
                    "memory": max(1, int(env.get("memory_mb", 4096)) // 1024),
                    "disk": max(1, int(env.get("storage_mb", 10240)) // 1024),
                },
                "docker_image": env.get("docker_image"),
            }
        )
    return rows


def family_maintenance_packages(builder: dict[str, Any]) -> list[Path]:
    """Return the released natural+hidden maintenance packages of the fork group."""
    task_id = builder["task_id"]
    stem = task_id[: -len("-builder")] if task_id.endswith("-builder") else task_id
    candidates: list[Path] = []
    maintenance_root = RELEASE / "harbor/maintenance_tasks"
    for package in sorted(maintenance_root.iterdir(), key=lambda p: p.name):
        if not package.is_dir():
            continue
        name = package.name
        if name == task_id:
            continue
        if name.startswith(stem + "-") or name == stem:
            candidates.append(package)
    if not candidates:
        # fall back: match on fork_group_id recorded in the builder provenance
        group = builder.get("fork_group_id")
        if group:
            candidates = [
                p
                for p in sorted(maintenance_root.iterdir())
                if p.is_dir()
                and (base.load_provenance(p).get("fork_group_id") == group)
            ]
    return sorted(candidates, key=lambda p: p.name)


def base_family_name(builder: dict[str, Any]) -> str:
    task_id = builder["task_id"]
    return task_id[: -len("-builder")] if task_id.endswith("-builder") else task_id


# ------------------------------------------------------------------- sandbox cell
async def wait_destroyed(client: TCloudClient, name: str, deadline_seconds: float = 120) -> bool:
    deadline = time.monotonic() + deadline_seconds
    while time.monotonic() < deadline:
        try:
            remaining = max(0.01, deadline - time.monotonic())
            rows = await asyncio.wait_for(client.list(), timeout=min(15, remaining))
            if name not in sandbox_names(rows):
                return True
        except Exception:  # noqa: BLE001
            pass
        await asyncio.sleep(2)
    return False


async def run_sandbox_cell(
    *,
    cfg: dict[str, Any],
    run: dict[str, Any],
    client: TCloudClient,
    image: str,
    name_prefix: str,
    quota: dict[str, int],
    phases: list[dict[str, Any]],
    log_dir: Path,
    logger: Callable[[str], None],
    args: argparse.Namespace,
    overlay_tar: Path,
) -> dict[str, Any]:
    """Run ordered phases in one sandbox with per-attempt infra retries.

    phases: [{"label","type": prompt_agent|upload_tests|run_test|exec|snapshot|judge, ...}]
    """
    log_dir.mkdir(parents=True, exist_ok=True)
    log_file = log_dir / "cell.log"
    log = log_file.open("a", encoding="utf-8")

    def log_(message: str) -> None:
        log.write(f"[{time.strftime('%Y-%m-%dT%H:%M:%S')}] {message}\n")
        log.flush()
        logger(message)

    outcome: dict[str, Any] = {"ok": False, "sandbox": None, "attempts": 0}
    last_error: Optional[str] = None
    for attempt in range(1, args.sandbox_retries + 2):
        attempt_dir = log_dir / f"attempt-{time.time_ns()}-{secrets.token_hex(4)}"
        attempt_dir.mkdir()
        outcome.setdefault("attempt_log_dirs", []).append(str(attempt_dir))
        outcome["log_dir"] = str(attempt_dir)
        cell_data: dict[str, Any] = {}
        attempt_error = None
        name = f"{name_prefix}-{attempt}-{secrets.token_hex(4)}"
        outcome["attempts"] = attempt
        created = False
        try:
            payload = {
                "name": name,
                "nameZh": f"{name}-{secrets.token_hex(3)}-{int(time.time())}",
                "description": cfg.get("description", name_prefix),
                "image": image,
                "ttl": args.ttl,
                "env": {},
                "label": {"weizhipin.com/cluster": run["cluster"]},
                "quota": quota,
                "ownerList": [run["owner"]],
            }
            (attempt_dir / f"request_{attempt}.json").write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            log_(f"attempt {attempt}: create {name} image={image}")
            await client.create(payload)
            created = True
            await client.wait_ready(name, args.ready_timeout_sec)
            log_(f"attempt {attempt}: ready")

            async def exec_phase(
                label: str, command: str, timeout: int, *, check: bool = False,
            ) -> dict[str, Any]:
                result = await client.exec(name, NO_PROXY_PREFIX + command, timeout=timeout)
                (attempt_dir / f"{label}.stdout.log").write_text(
                    str(result.get("stdout", "")), encoding="utf-8"
                )
                (attempt_dir / f"{label}.stderr.log").write_text(
                    str(result.get("stderr", "")), encoding="utf-8"
                )
                if check and result.get("exitCode") != 0:
                    raise TCloudError(f"{label} failed exit={result.get('exitCode')}")
                return result

            # Every cell receives its selected source, never the image's baked app.
            await client.upload(name, overlay_tar, "/tmp/overlay.tar.gz")
            log_("attempt: overlay repository state")
            await exec_phase(
                "overlay", base.source_overlay_command(overlay_tar), 300, check=True,
            )
            rebuild = base.native_rebuild_command(cfg["task_id"])
            if rebuild is not None:
                native_result = await exec_phase(
                    "native_rebuild", rebuild, max(300, args.verifier_timeout_sec),
                )
                native_exit = native_result.get("exitCode")
                if native_exit != 0:
                    if (
                        cfg.get("model_artifact_judge")
                        and type(native_exit) is int
                        and native_exit > 0
                        and native_exit not in range(124, 128)
                        and native_exit not in range(129, 193)
                    ):
                        cell_data["native_compile_rejection"] = {
                            "exitCode": native_exit,
                            "stdout": str(native_result.get("stdout", "")),
                            "stderr": str(native_result.get("stderr", "")),
                            "stdout_log": str(attempt_dir / "native_rebuild.stdout.log"),
                            "stderr_log": str(attempt_dir / "native_rebuild.stderr.log"),
                        }
                        outcome.update({"ok": True, "sandbox": name, "data": cell_data, "error": None})
                        last_error = None
                        break
                    raise TCloudError(f"native_rebuild failed exit={native_exit}")

            for phase in phases:
                label = phase["label"]
                kind = phase["type"]
                if kind == "prompt_agent":
                    prompt_path = attempt_dir / f"{label}.prompt.md"
                    prompt_path.write_text(phase["prompt"], encoding="utf-8")
                    await client.upload(name, prompt_path, "/tmp/prompt.md")
                    log_(f"attempt: agent phase {label} (model={phase['model']})")

                    async def execute_shell(command: str, timeout: int) -> dict[str, Any]:
                        requested_timeout = max(1, int(timeout))
                        tool_started = time.monotonic()
                        try:
                            result = await client.exec(
                                name, NO_PROXY_PREFIX + "cd /app\n" + command,
                                timeout=requested_timeout,
                            )
                            return {
                                "exitCode": result.get("exitCode"),
                                "stdout": str(result.get("stdout", "")),
                                "stderr": str(result.get("stderr", "")),
                            }
                        except TCloudError as error:
                            if (
                                "context deadline exceeded" not in str(error)
                                or time.monotonic() - tool_started < requested_timeout - 1
                            ):
                                raise
                            return {
                                "exitCode": 124,
                                "stdout": "",
                                "stderr": (
                                    f"Command exceeded its {requested_timeout}-second tool deadline; "
                                    f"sandbox transport reported: {error}"
                                ),
                            }
                        except Exception as error:  # noqa: BLE001
                            raise TCloudError(
                                f"sandbox exec failed: {type(error).__name__}: {error}"
                            ) from error

                    framework = phase.get("framework", "shell")
                    if framework == "codex":
                        agent = await run_codex_agent(
                            execute_shell=execute_shell,
                            endpoint=phase["endpoint"], api_key=phase["api_key"],
                            model=phase["model"], prompt=phase["prompt"],
                            logs_dir=attempt_dir / f"{label}.codex-attempt-{attempt}",
                            timeout_sec=phase.get("timeout_sec", args.agent_timeout_sec),
                            tool_timeout_sec=args.tool_timeout_sec,
                            max_steps=args.max_agent_steps,
                        )
                    elif framework == "codex-native":
                        agent = await run_native_codex(
                            client=client, sandbox=name, model=phase["model"],
                            endpoint=phase["endpoint"], api_key=phase["api_key"],
                            prompt=phase["prompt"], logs_dir=attempt_dir / f"{label}.codex-native",
                            timeout_sec=phase.get("timeout_sec", args.agent_timeout_sec),
                            setup_timeout_sec=args.agent_setup_timeout_sec,
                            gateway=phase.get("gateway"),
                        )
                    elif framework == "claude-native":
                        agent = await run_native_claude(
                            client=client, sandbox=name, model=phase["model"],
                            endpoint=phase["endpoint"], api_key=phase["api_key"],
                            prompt=phase["prompt"], logs_dir=attempt_dir / f"{label}.claude-native",
                            timeout_sec=phase.get("timeout_sec", args.agent_timeout_sec),
                            setup_timeout_sec=args.agent_setup_timeout_sec,
                            max_turns=args.max_agent_steps,
                            gateway=phase.get("gateway"),
                        )
                    elif framework == "pi":
                        agent = await run_pi_agent(
                            execute_shell=execute_shell,
                            endpoint=phase["endpoint"], api_key=phase["api_key"],
                            model=phase["model"], prompt=phase["prompt"],
                            logs_dir=attempt_dir / f"{label}.pi-attempt-{attempt}",
                            timeout_sec=phase.get("timeout_sec", args.agent_timeout_sec),
                            tool_timeout_sec=args.tool_timeout_sec,
                        )
                    elif framework != "shell":
                        agent = await run_harbor_agent(
                            client=client, sandbox=name, framework=phase["framework"],
                            model=phase["model"], endpoint=phase["endpoint"], api_key=phase["api_key"],
                            prompt=phase["prompt"], logs_dir=attempt_dir / f"{label}.harbor-attempt-{attempt}",
                            timeout_sec=phase.get("timeout_sec", args.agent_timeout_sec), args=args,
                            max_steps=args.max_agent_steps, sdk=phase.get("sdk"),
                        )
                    else:
                        agent = await run_agent(
                            endpoint=phase.get("endpoint", run["endpoint"]),
                            api_key=phase.get("api_key", run["api_key"]),
                            model=phase["model"],
                            prompt=prompt_path.read_text(encoding="utf-8"),
                            execute_shell=execute_shell,
                            trajectory_path=attempt_dir / f"{label}.trajectory.jsonl",
                            final_message_path=attempt_dir / f"{label}.final.txt",
                            max_steps=args.max_agent_steps,
                            max_output_tokens=args.max_output_tokens,
                            api_timeout_sec=args.api_timeout_sec,
                            api_retry_delays_sec=tuple(args.api_retry_delays_sec),
                            tool_timeout_sec=args.tool_timeout_sec,
                            total_timeout_sec=phase.get("timeout_sec", args.agent_timeout_sec),
                            wire_api=phase.get("wire_api", "chat"),
                            user_agent=phase.get("user_agent", "spcb-runner/1.0"),
                            reasoning_effort=phase.get("reasoning_effort"),
                            on_event=lambda event: log_("event " + json.dumps(event, sort_keys=True)[:1200]),
                        )
                    log_(
                        f"attempt: agent {label} status={agent['status']} "
                        f"steps={agent['steps']} tools={agent['tool_calls']} "
                        f"usage={json.dumps(agent['usage'])}"
                    )
                    cell_data[label] = agent
                    if agent["status"] in {"api_error", "protocol_error"}:
                        # EVALUATION.md rule 3: an infrastructure-invalid cell is
                        # rerun or leaves the result incomplete; it is never a
                        # model outcome.  Raising here hands the round back to the
                        # sandbox retry loop, which re-runs it from the same
                        # carried repository state; exhaustion marks the
                        # trajectory invalid instead of scoring it as a failure.
                        raise TCloudError(
                            f"infrastructure: agent {agent['status']} during {label} "
                            f"after {agent.get('steps')} steps"
                        )
                elif kind == "upload_tree":
                    # phase["local"] tree -> /tests (contents), or phase["remote_target"]
                    remote_target = phase.get("remote_target", "/tests")
                    if phase.get("as_archive_into"):
                        archive = base.archive_tree(phase["local"])
                        await client.upload(name, archive, "/tmp/tree.tar.gz")
                        await exec_phase(
                            f"{label}.upload",
                            "set -e; "
                            f"printf '%s  %s\\n' {shlex.quote(base.sha256_file(archive))} /tmp/tree.tar.gz | sha256sum -c - && "
                            f"rm -rf {remote_target} && mkdir -p {remote_target} && "
                            f"tar -xzf /tmp/tree.tar.gz -C {remote_target} && "
                            f"rm -f /tmp/tree.tar.gz && chmod -R a+rX {remote_target}",
                            300,
                            check=True,
                        )
                    else:
                        raise TCloudError("upload_tree requires as_archive_into")
                elif kind == "exec":
                    result = await exec_phase(label, phase["command"], phase.get("timeout", 300))
                    cell_data[label] = {"exitCode": result.get("exitCode")}
                    if phase.get("check") and result.get("exitCode") != 0:
                        raise TCloudError(f"{label} failed exit={result.get('exitCode')}")
                elif kind == "run_test_script":
                    # run bash /tests/test.sh and record exit + reward markers
                    timeout = phase.get("timeout", args.verifier_timeout_sec)
                    env_extra = phase.get("env_export", "")
                    command = (
                        f"set -e; export PATH=/opt/venv/bin:$PATH; cd /app; export VERIFIER_LOG_DIR=/logs/verifier "
                        f"REPOHEALTH_APP_DIR=/app {env_extra}; rm -rf /logs/verifier; "
                        f"mkdir -p /logs/verifier; set +e; bash {phase['script_path']} "
                        f">/tmp/v.stdout 2>/tmp/v.stderr; rc=$?; set -e; "
                        f"echo VERIFIER_EXIT=$rc; "
                        f"echo '--- future ---'; cat /logs/verifier/future-reward.txt 2>/dev/null || true; "
                        f"echo '--- regression ---'; cat /logs/verifier/regression-reward.txt 2>/dev/null || true; "
                        f"echo '--- joint ---'; cat /logs/verifier/reward.txt 2>/dev/null || true"
                    )
                    result = await client.exec(
                        name, NO_PROXY_PREFIX + command, timeout=timeout
                    )
                    (attempt_dir / f"{label}.stdout.log").write_text(
                        str(result.get("stdout", "")), encoding="utf-8"
                    )
                    if result.get("exitCode") != 0:
                        raise TCloudError(f"{label} exec failed exit={result.get('exitCode')}")
                    cell_data[label] = base.parse_reward(result)
                    cell_data[label]["exitCode"] = result.get("exitCode")
                    log_(f"attempt: test {label} result={cell_data[label]}")
                    if cell_data[label]["verifier_exit"] is None:
                        raise TCloudError(f"{label} produced no markers")
                    if cell_data[label]["verifier_exit"] not in (0, 1):
                        raise TCloudError(f"{label} infrastructure-invalid exit={cell_data[label]['verifier_exit']}")
                elif kind == "run_test_exit":
                    # BPS round suites often only exit nonzero on failure.
                    timeout = phase.get("timeout", args.verifier_timeout_sec)
                    command = (
                        f"set -e; export PATH=/opt/venv/bin:$PATH; cd /app; export VERIFIER_LOG_DIR=/logs/verifier "
                        f"REPOHEALTH_APP_DIR=/app; rm -rf /logs/verifier; mkdir -p /logs/verifier; "
                        f"set +e; bash {phase['script_path']} >/tmp/v.stdout 2>/tmp/v.stderr; rc=$?; "
                        f"set -e; echo VERIFIER_EXIT=$rc; "
                        f"if [ -s /logs/verifier/reward.txt ]; then "
                        f"echo '--- reward ---'; cat /logs/verifier/reward.txt; fi"
                    )
                    result = await client.exec(
                        name, NO_PROXY_PREFIX + command, timeout=timeout
                    )
                    (attempt_dir / f"{label}.stdout.log").write_text(
                        str(result.get("stdout", "")), encoding="utf-8"
                    )
                    if result.get("exitCode") != 0:
                        raise TCloudError(f"{label} exec failed exit={result.get('exitCode')}")
                    stdout = str(result.get("stdout", ""))
                    exit_match = re.search(r"^VERIFIER_EXIT=(-?\d+)$", stdout, re.MULTILINE)
                    reward_match = re.search(r"^--- reward ---\s*$\s*([01])", stdout, re.MULTILINE)
                    cell_data[label] = {
                        "verifier_exit": int(exit_match.group(1)) if exit_match else None,
                        "reward": int(reward_match.group(1)) if reward_match else None,
                    }
                    log_(f"attempt: test {label} exit={cell_data[label]}")
                    if cell_data[label]["verifier_exit"] is None:
                        raise TCloudError(f"{label} produced no exit marker")
                    if cell_data[label]["verifier_exit"] not in (0, 1):
                        raise TCloudError(f"{label} infrastructure-invalid exit={cell_data[label]['verifier_exit']}")
                elif kind == "snapshot":
                    result = await exec_phase(
                        label, "tar -czf /tmp/snapshot.tar.gz -C /app .", 600
                    )
                    if result.get("exitCode") != 0:
                        raise TCloudError(f"snapshot {label} failed")
                    local = attempt_dir / f"{label}.tar.gz"
                    await client.download(name, "/tmp/snapshot.tar.gz", local)
                    cell_data[label] = {"archive": str(local)}
                else:
                    raise TCloudError(f"unknown phase type {kind}")

            outcome.update({"ok": True, "sandbox": name, "data": cell_data, "error": None})
            last_error = None
            break
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001 - infra retry
            last_error = f"{type(error).__name__}: {error}"
            attempt_error = last_error
            log_(f"attempt {attempt} FAILED: {last_error}")
            if attempt <= args.sandbox_retries:
                await asyncio.sleep(args.sandbox_backoff_sec * (2 ** (attempt - 1)))
        finally:
            (attempt_dir / "attempt.json").write_text(
                json.dumps(
                    {"sandbox": name, "ok": outcome["ok"], "error": attempt_error, "data": cell_data},
                    indent=2, sort_keys=True,
                ) + "\n", encoding="utf-8",
            )
            if created:
                try:
                    await asyncio.wait_for(client.destroy(name), timeout=60)
                    await wait_destroyed(client, name)
                except Exception as error:  # noqa: BLE001
                    log_(f"destroy error: {error}")
    outcome["error"] = last_error
    log.close()
    return outcome


# ----------------------------------------------------------------- builder stage
def round_tests_of(builder: dict[str, Any]) -> list[dict[str, Any]]:
    tests = []
    for round_ in builder["rounds"]:
        if round_["test_script"].is_file():
            tests.append(round_)
    return tests


def cumulative_prefix_passes(final_round_result: dict[str, Any] | None) -> bool:
    """Branch-point verdict for one judged round suite.

    A round passes when its shipped suite exits 0 and reports a non-zero
    reward.  Missing detail (no suite shipped, infra failure, absent reward)
    never counts as a pass.
    """
    if not final_round_result:
        return False
    reward = final_round_result.get("reward")
    if reward is None:
        return False
    try:
        reward_value = float(reward)
    except (TypeError, ValueError):
        return False
    return bool(final_round_result.get("verifier_exit") == 0 and reward_value != 0.0)


async def build_trajectory(
    builder: dict[str, Any],
    model: str,
    run: dict[str, Any],
    client: TCloudClient,
    image: str,
    args: argparse.Namespace,
) -> dict[str, Any]:
    task_id = builder["task_id"]
    system = run.get("builder_systems", {}).get(model, {"model": model, "framework": "shell"})
    route = run["model_runtime"][system["model"]]
    out_dir: Path = run["builder_dir"] / quote(model, safe="") / task_id
    out_dir.mkdir(parents=True, exist_ok=True)

    def log_(message: str) -> None:
        with (out_dir / "trajectory.log").open("a", encoding="utf-8") as handle:
            handle.write(f"[{time.strftime('%Y-%m-%dT%H:%M:%S')}] {message}\n")

    record: dict[str, Any] = {
        "task_id": task_id,
        "model": system["model"],
        "framework": system["framework"],
        "system_id": model,
        "image": image,
        "rounds": [],
        "status": "invalid",
        "invalid_reason": None,
        "rounds_completed": 0,
        "bps": False,
        "usage": {
            "prompt_tokens": 0,
            "completion_tokens": 0,
            "total_tokens": 0,
            "reasoning_tokens": 0,
        },
    }
    if not builder["rounds"]:
        record["invalid_reason"] = "builder package has no steps/round-* directories"
        return record
    missing_suites = [
        round_["name"] for round_ in builder["rounds"]
        if not round_["test_script"].is_file()
    ]
    if missing_suites:
        record["invalid_reason"] = f"retained round test suites missing: {', '.join(missing_suites)}"
        return record
    carry: Optional[Path] = None
    log_(f"trajectory start model={model} rounds={builder['round_names']}")
    if args.sandbox_strategy == "per-family":
        # One workspace for the whole builder trajectory.  EVALUATION.md has the
        # builder "see the prefix rounds in order", i.e. one continuous session
        # whose only carry-over is its own repository state; keeping that state
        # in a single /app preserves the round boundary semantics while cutting
        # sandbox creations by k, which is what makes long trajectories viable
        # on a flaky sandbox platform.
        phases: list[dict[str, Any]] = []
        for index, round_ in enumerate(builder["rounds"], start=1):
            phases.append(
                {
                    "label": f"agent_round_{index:02d}",
                    "type": "prompt_agent",
                    "model": system["model"],
                    "framework": system["framework"],
                    "endpoint": route["endpoint"],
                    "api_key": route["api_key"],
                    "sdk": route.get("sdk"),
                    "prompt": BUILDER_ROLE
                    + round_["instruction"].read_text(encoding="utf-8"),
                    "timeout_sec": args.round_agent_timeout_sec,
                }
            )
        phases.append({"label": "repo_snapshot", "type": "snapshot"})
        cell = await run_sandbox_cell(
            cfg={"task_id": task_id, "description": f"{task_id} rounds 1..{len(builder['rounds'])} in one workspace"},
            run=run,
            client=client,
            image=image,
            name_prefix=f"rhbf-{task_id[:34]}",
            quota=builder["quota"],
            phases=phases,
            log_dir=out_dir,
            logger=lambda message: None,  # noqa: E731
            args=args,
            overlay_tar=base.archive_tree(builder["package"] / "environment/app"),
        )
        if cell["ok"]:
            snapshot = cell["data"].get("repo_snapshot", {})
            archive = Path(snapshot.get("archive", "")) if snapshot.get("archive") else None
            for index, round_ in enumerate(builder["rounds"], start=1):
                agent = cell["data"].get(f"agent_round_{index:02d}", {})
                record["rounds"].append(
                    {
                        "round": round_["name"],
                        "ok": True,
                        "error": None,
                        "sandbox": cell.get("sandbox"),
                        "agent_status": agent.get("status"),
                        "usage": agent.get("usage"),
                        "framework": agent.get("framework", "shell"),
                        "agent_version": agent.get("agent_version"),
                    }
                )
                for key in record["usage"]:
                    record["usage"][key] += (agent.get("usage") or {}).get(key) or 0
            record["rounds_completed"] = len(builder["rounds"])
            if archive and archive.is_file():
                carry = archive
        else:
            record["status"] = "invalid"
            record["invalid_reason"] = (
                f"infra failure in the shared round workspace: {cell['error']}"
            )
            log_(f"shared round workspace invalid: {cell['error']}")
    else:
        for index, round_ in enumerate(builder["rounds"], start=1):
            round_dir = out_dir / f"round-{index:02d}"
            phase_logger = lambda message: None  # noqa: E731
            phases: list[dict[str, Any]] = [
                {
                    "label": "agent",
                    "type": "prompt_agent",
                    "model": system["model"],
                    "framework": system["framework"],
                    "endpoint": route["endpoint"],
                    "api_key": route["api_key"],
                    "sdk": route.get("sdk"),
                    "prompt": BUILDER_ROLE
                    + round_["instruction"].read_text(encoding="utf-8"),
                    "timeout_sec": args.round_agent_timeout_sec,
                },
                {"label": "repo_snapshot", "type": "snapshot"},
            ]
            cell = await run_sandbox_cell(
                cfg={"task_id": task_id, "description": f"{task_id} round {round_['name']}"},
                run=run,
                client=client,
                image=image,
                name_prefix=f"rhbb-{task_id[:34]}-r{index}",
                quota=builder["quota"],
                phases=phases,
                log_dir=round_dir,
                logger=phase_logger,
                args=args,
                overlay_tar=carry if carry is not None else base.archive_tree(builder["package"] / "environment/app"),
            )
            round_record = {
                "round": round_["name"],
                "ok": cell["ok"],
                "error": cell["error"],
                "sandbox": cell.get("sandbox"),
            }
            if cell["ok"]:
                snapshot = cell["data"].get("repo_snapshot", {})
                archive = Path(snapshot.get("archive", "")) if snapshot.get("archive") else None
                agent = cell["data"].get("agent", {})
                round_record["agent_status"] = agent.get("status")
                round_record["usage"] = agent.get("usage")
                for key in record["usage"]:
                    record["usage"][key] += (agent.get("usage") or {}).get(key) or 0
                round_record["framework"] = agent.get("framework", "shell")
                round_record["agent_version"] = agent.get("agent_version")
                if archive and archive.is_file():
                    carry = archive
                record["rounds"].append(round_record)
                record["rounds_completed"] = index
            else:
                round_record["usage"] = {}
                record["rounds"].append(round_record)
                record["status"] = "invalid"
                record["invalid_reason"] = (
                    f"infra failure at {round_['name']}: {cell['error']}"
                )
                log_(f"round {round_['name']} invalid: {cell['error']}")
                # keep going: later rounds cannot help without repo state, stop here
                break
    if record["rounds_completed"] < len(builder["rounds"]):
        return record
    if carry is None:
        record["invalid_reason"] = "final repository snapshot missing"
        return record

    # ---- BPS judge: every retained round contract runs against the final repo.
    judge_dir = out_dir / "bps-judge"
    phases: list[dict[str, Any]] = []
    indexed_shipped = list(enumerate(builder["rounds"], start=1))
    for index, round_ in indexed_shipped:
        label = f"judge_{index:02d}"
        phases.append(
            {
                "label": label,
                "type": "upload_tree",
                "local": round_["tests"],
                "remote_target": "/tests",
                "as_archive_into": True,
            }
        )
        phases.append(
            {
                "label": label,
                "type": "run_test_exit",
                "script_path": "/tests/test.sh",
                "env_export": "",
                "timeout": args.verifier_timeout_sec,
            }
        )
    judge_cell = await run_sandbox_cell(
        cfg={
            "task_id": task_id, "description": f"{task_id} cumulative BPS judge",
            "model_artifact_judge": True,
        },
        run=run,
        client=client,
        image=image,
        name_prefix=f"rhbj-{task_id[:34]}",
        quota=builder["quota"],
        phases=phases,
        log_dir=judge_dir,
        logger=lambda message: None,  # noqa: E731
        args=args,
        overlay_tar=carry,
    )
    final_archive = Path(judge_cell["log_dir"]) / "final_repo.tar.gz"
    if carry.is_file():
        shutil.copyfile(carry, final_archive)
    record["artifact_archive"] = str(final_archive)
    if not judge_cell["ok"]:
        record["status"] = "invalid"
        record["invalid_reason"] = f"BPS judge infra failure: {judge_cell['error']}"
        return record
    native_rejection = judge_cell["data"].get("native_compile_rejection")
    if native_rejection is not None:
        record.update({
            "status": "fail",
            "bps": False,
            "failure_stage": "native_compile",
            "native_compile_rejection": native_rejection,
            "round_verdicts": {},
            "bps_contract": "all_retained_round_suites",
            "shipped_round_tests": len(indexed_shipped),
        })
        record["repo_stats"] = repo_stats_versus_gold(builder, final_archive)
        log_(f"trajectory finished bps=False native_compile_exit={native_rejection['exitCode']}")
        return record
    verdicts: dict[str, Any] = {}
    for index, round_ in indexed_shipped:
        result = judge_cell["data"].get(f"judge_{index:02d}", {})
        verdicts[round_["name"]] = {
            "pass": cumulative_prefix_passes(result),
            "verifier_exit": result.get("verifier_exit"),
            "reward": result.get("reward"),
        }
    passed_all = bool(indexed_shipped) and all(row["pass"] for row in verdicts.values())
    record["round_verdicts"] = verdicts
    record["bps"] = passed_all
    record["bps_contract"] = "all_retained_round_suites"
    record["status"] = "pass" if passed_all else "fail"
    record["shipped_round_tests"] = len(indexed_shipped)
    record["repo_stats"] = repo_stats_versus_gold(builder, final_archive)
    log_(f"trajectory finished bps={passed_all} verdicts={json.dumps(verdicts)}")
    return record


def repo_stats_versus_gold(builder: dict[str, Any], artifact_archive: Path) -> dict[str, Any]:
    """Changed/added/deleted source files vs the released reference checkpoint."""
    try:
        reference_app = None
        for package in family_maintenance_packages(builder):
            candidate = package / "environment/app"
            if candidate.is_dir():
                reference_app = candidate
                break
        if reference_app is None or not artifact_archive.is_file():
            return {}
        temp = Path(tempfile.mkdtemp(prefix="rhb-artifact-diff-"))
        atexit.register(shutil.rmtree, temp, ignore_errors=True)
        base.safe_extract(artifact_archive, temp / "artifact")
        work = temp / "artifact"
        base_files = {}
        for path in sorted(reference_app.rglob("*")):
            if path.is_file() and not path.is_symlink():
                rel = path.relative_to(reference_app).as_posix()
                if not _source_file(rel):
                    continue
                base_files[rel] = base.sha256_file(path)
        changed, added, deleted = [], [], []
        work_files = {}
        for path in sorted(work.rglob("*")):
            if path.is_file() and not path.is_symlink():
                rel = path.relative_to(work).as_posix()
                if not _source_file(rel):
                    continue
                work_files[rel] = base.sha256_file(path)
                if rel not in base_files:
                    added.append(rel)
                elif base_files[rel] != work_files[rel]:
                    changed.append(rel)
        deleted = [rel for rel in base_files if rel not in work_files]
        return {
            "changed": sorted(changed),
            "added": sorted(added),
            "deleted": sorted(deleted),
            "changed_count": len(changed),
            "added_count": len(added),
            "deleted_count": len(deleted),
        }
    except Exception:  # noqa: BLE001 - diagnostics only
        return {}


def _source_file(rel: str) -> bool:
    lowered = rel.lower()
    if any(part in base.IGNORED_PATH_PARTS for part in Path(rel).parts):
        return False
    return not (
        rel.endswith(".pyc")
        or rel.endswith(".pyo")
        or ".egg-info" in rel
        or rel.endswith(".tar.gz")
        or rel.endswith(".so")
    )


# ------------------------------------------------------------- maintainer stage
async def maintain_cell(
    *,
    builder_model: str,
    maintainer_model: str,
    builder: dict[str, Any],
    branch_package: Path,
    artifact_archive: Path | None,
    run: dict[str, Any],
    client: TCloudClient,
    image: str,
    args: argparse.Namespace,
    out_dir: Path,
) -> dict[str, Any]:
    out_dir.mkdir(parents=True, exist_ok=True)
    cfg = base.task_config(branch_package)
    prompt = MAINTAINER_ROLE + cfg["instruction"]
    phases: list[dict[str, Any]] = [
        {
            "label": "agent",
            "type": "prompt_agent",
            "model": maintainer_model,
            "framework": args.maintainer_framework,
            "endpoint": run["model_runtime"][maintainer_model]["endpoint"],
            "api_key": run["model_runtime"][maintainer_model]["api_key"],
            "prompt": prompt,
            "timeout_sec": args.agent_timeout_sec,
        },
        {"label": "maintained_snapshot", "type": "snapshot"},
        {
            "label": "tests",
            "type": "upload_tree",
            "local": branch_package / "tests",
            "remote_target": "/tests",
            "as_archive_into": True,
        },
        {
            "label": "verifier",
            "type": "run_test_script",
            "script_path": "/tests/test.sh",
            "env_export": "",
            "timeout": args.verifier_timeout_sec,
        },
    ]
    cell = await run_sandbox_cell(
        cfg={"task_id": cfg["task_id"], "description": f"{cfg['task_id']} maintain {maintainer_model} on {builder_model}"},
        run=run,
        client=client,
        image=image,
        name_prefix=f"rhbm-{cfg['task_id'][:30]}",
        quota=cfg["quota"],
        phases=phases,
        log_dir=out_dir,
        logger=lambda message: None,  # noqa: E731
        args=args,
        overlay_tar=(
            artifact_archive if artifact_archive is not None
            else base.archive_tree(branch_package / "environment/app")
        ),
    )
    result: dict[str, Any] = {
        "task_id": cfg["task_id"],
        "branch_kind": cfg.get("branch_kind"),
        "task_family": cfg.get("task_family"),
        "builder_model": builder_model,
        "maintainer_model": maintainer_model,
        "maintainer_framework": args.maintainer_framework,
        "ok": cell["ok"],
        "error": cell["error"],
        "sandbox": cell.get("sandbox"),
        "attempt_log_dirs": cell.get("attempt_log_dirs", []),
    }
    if cell["ok"]:
        result["maintained_archive"] = (cell["data"].get("maintained_snapshot") or {}).get("archive")
        agent = cell["data"].get("agent", {})
        verifier = cell["data"].get("verifier", {})
        joint = verifier.get("joint_reward")
        result.update(
            {
                "joint": joint,
                "future": verifier.get("future_reward"),
                "regression": verifier.get("regression_reward"),
                "verifier_exit": verifier.get("verifier_exit"),
                "agent_status": agent.get("status"),
                "usage": agent.get("usage"),
                "agent_version": agent.get("agent_version"),
                "harbor_version": agent.get("harbor_version"),
            }
        )
    preserve_previous_receipt(out_dir / "result.json")
    (out_dir / "result.json").write_text(
        json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8"
    )
    return result


def preserve_previous_receipt(path: Path) -> None:
    """Retain the previous coordinate receipt before an invalid-cell rerun writes."""
    if path.is_file():
        previous = path.with_name(f"{path.stem}.attempt-{time.time_ns()}-{secrets.token_hex(4)}.json")
        shutil.copy2(path, previous)


# ------------------------------------------------------------------ orchestration
def existing_builder_records(builder_dir: Path) -> dict[str, dict[str, dict[str, Any]]]:
    """model -> task_id -> record, reloaded from disk (resume source of truth)."""
    records: dict[str, dict[str, dict[str, Any]]] = {}
    if not builder_dir.is_dir():
        return records
    for model_dir in sorted(builder_dir.iterdir()):
        if not model_dir.is_dir():
            continue
        model = unquote(model_dir.name)
        records.setdefault(model, {})
        for record_file in model_dir.glob("*/record.json"):
            try:
                record = json.loads(record_file.read_text(encoding="utf-8"))
            except (OSError, json.JSONDecodeError):
                continue
            records[model][record.get("task_id")] = record
    return records


def builder_phase_jobs(
    roster: list[dict[str, Any]], models: list[str], existing: dict[str, dict[str, dict[str, Any]]]
) -> list[tuple[str, dict[str, Any]]]:
    """(model, builder) pairs that still need a K-step trajectory.

    Completed trajectories (status pass/fail) are skipped so re-running a model
    only executes its missing families; no_image/invalid cells are retried
    (e.g. after the missing builder images are published and the binding grows).
    """
    jobs: list[tuple[str, dict[str, Any]]] = []
    for builder in roster:
        for model in models:
            record = existing.get(model, {}).get(builder["task_id"])
            if record is not None and record.get("status") in {"pass", "fail"}:
                continue
            jobs.append((model, builder))
    return jobs


async def run_stage_builder(
    jobs: list[tuple[str, dict[str, Any]]],
    run: dict[str, Any],
    client: TCloudClient,
    binding: dict[str, str],
    args: argparse.Namespace,
    progress: Any,
    existing: dict[str, dict[str, dict[str, Any]]],
) -> dict[str, dict[str, dict[str, Any]]]:
    semaphore = asyncio.Semaphore(args.concurrency)
    results = {model: dict(records) for model, records in existing.items()}
    done = 0

    async def work(model: str, builder: dict[str, Any]) -> None:
        nonlocal done
        task_id = builder["task_id"]
        image = binding.get(task_id)
        record: dict[str, Any]
        if image is None:
            record = {
                "task_id": task_id, "model": model, "image": None,
                "status": "no_image",
                "invalid_reason": "no runtime image binding for builder package",
                "bps": False,
            }
            target = run["builder_dir"] / quote(model, safe="") / task_id
            target.mkdir(parents=True, exist_ok=True)
            preserve_previous_receipt(target / "record.json")
            (target / "record.json").write_text(json.dumps(record, indent=2) + "\n")
        else:
            async with semaphore:
                record = await build_trajectory(builder, model, run, client, image, args)
            target = run["builder_dir"] / quote(model, safe="") / task_id
            target.mkdir(parents=True, exist_ok=True)
            preserve_previous_receipt(target / "record.json")
            (target / "record.json").write_text(
                json.dumps(record, indent=2, sort_keys=True, default=str) + "\n"
            )
        results.setdefault(model, {})[task_id] = record
        done += 1
        if progress is not None:
            progress.update(1)
        with (run["exp_dir"] / "builder_progress.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(
                {"model": model, "task_id": task_id, "status": record["status"],
                 "bps": bool(record.get("bps"))}, sort_keys=True) + "\n")

    await asyncio.gather(*(work(model, builder) for model, builder in jobs))
    return results


def existing_maintainer_cells(
    maintainer_root: Path,
) -> dict[tuple[str, str, str, str], dict[str, Any]]:
    """(builder_model, maintainer_model, family, branch) -> result."""
    cells: dict[tuple[str, str, str, str], dict[str, Any]] = {}
    if not maintainer_root.is_dir():
        return cells
    for builder_model in sorted(maintainer_root.iterdir()):
        if not builder_model.is_dir():
            continue
        for maintainer_model in sorted(builder_model.iterdir()):
            if not maintainer_model.is_dir():
                continue
            for family_dir in sorted(maintainer_model.iterdir()):
                if not family_dir.is_dir():
                    continue
                for branch_dir in sorted(family_dir.iterdir()):
                    result_file = branch_dir / "result.json"
                    if result_file.is_file():
                        try:
                            result = json.loads(result_file.read_text(encoding="utf-8"))
                        except (OSError, json.JSONDecodeError):
                            continue
                        cells[(unquote(builder_model.name), unquote(maintainer_model.name), family_dir.name, branch_dir.name)] = result
    return cells


def maintainer_phase_jobs(
    existing_builders: dict[str, dict[str, dict[str, Any]]],
    roster: list[dict[str, Any]],
    maintainer_models: list[str],
    binding: dict[str, str],
    existing_cells: dict[tuple[str, str, str, str], dict[str, Any]],
) -> list[dict[str, Any]]:
    """Every (BPS-successful builder artifact) x (maintainer panel model) x branch.

    Cells with a recorded verdict are skipped, so adding model X = run its
    K-step phase, then re-run this phase with the full panel list: only the
    missing cross cells execute.
    """
    jobs: list[dict[str, Any]] = []
    by_id = {builder["task_id"]: builder for builder in roster}
    for builder_model, records in existing_builders.items():
        for task_id, record in records.items():
            if not record.get("bps") or not record.get("artifact_archive"):
                continue
            builder = by_id.get(task_id)
            if builder is None:
                continue
            branches = family_maintenance_packages(builder)
            branch_cfgs = []
            for branch in branches:
                branch_cfg = base.task_config(branch)
                branch_cfg["runtime_image"] = binding.get(branch_cfg["task_id"])
                branch_cfgs.append(branch_cfg)
            archive = Path(record["artifact_archive"])
            for branch_cfg in branch_cfgs:
                if branch_cfg.get("runtime_image") is None:
                    continue
                for maintainer in maintainer_models:
                    key = (builder_model, maintainer, task_id, branch_cfg["task_id"])
                    cell = existing_cells.get(key)
                    if valid_cell(cell):
                        continue
                    jobs.append(
                        {
                            "builder_model": builder_model,
                            "maintainer": maintainer,
                            "task_id": task_id,
                            "branch_cfg": branch_cfg,
                            "image": branch_cfg["runtime_image"],
                            "archive": archive,
                            "builder_row": builder,
                        }
                    )
    return jobs


async def run_stage_maintainer(
    jobs: list[dict[str, Any]],
    run: dict[str, Any],
    client: TCloudClient,
    args: argparse.Namespace,
    progress: Any,
) -> dict[tuple[str, str, str, str], dict[str, Any]]:
    semaphore = asyncio.Semaphore(args.concurrency)
    results = existing_maintainer_cells(run["maintainer_dir"])
    seen: set[tuple[str, str, str, str]] = set()

    async def work(job: dict[str, Any]) -> None:
        key = (job["builder_model"], job["maintainer"], job["task_id"], job["branch_cfg"]["task_id"])
        if key in seen or valid_cell(results.get(key)):
            return
        seen.add(key)
        out_dir = (
            run["maintainer_dir"] / quote(job["builder_model"], safe="") / quote(job["maintainer"], safe="")
            / job["task_id"] / job["branch_cfg"]["task_id"]
        )
        branch_package = RELEASE / "harbor/maintenance_tasks" / job["branch_cfg"]["task_id"]
        async with semaphore:
            result = await maintain_cell(
                builder_model=job["builder_model"],
                maintainer_model=job["maintainer"],
                builder=job["builder_row"],
                branch_package=branch_package,
                artifact_archive=job["archive"],
                run=run,
                client=client,
                image=job["image"],
                args=args,
                out_dir=out_dir,
            )
        results[key] = result
        if progress is not None:
            progress.update(1)
        with (run["exp_dir"] / "maintainer_progress.jsonl").open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(
                {"builder": job["builder_model"], "maintainer": job["maintainer"],
                 "family": job["task_id"], "branch": job["branch_cfg"]["task_id"],
                 "joint": result.get("joint"), "ok": result.get("ok")}, sort_keys=True) + "\n")

    await asyncio.gather(*(work(job) for job in jobs))
    return results


def write_metrics_files(payload: dict[str, Any], run: dict[str, Any]) -> None:
    metrics_dir: Path = run["metrics_dir"]
    metrics_dir.mkdir(parents=True, exist_ok=True)
    (metrics_dir / "metrics.json").write_text(
        json.dumps(payload, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    lines: list[str] = []
    add = lines.append
    add("# SpaghettiCodeBench v4 full-protocol metrics")
    add("")
    add("Status: " + ("complete" if payload["complete"] else "incomplete"))
    add("Partial BPS/matrix rates use valid cells only; missing or invalid cells are excluded.")
    add("FMA/RF are unavailable until their required cells are complete; n/a is not zero.")
    add("")
    builders = sorted(payload["bps"])
    maintainers = sorted(payload["matrix"].get(builders[0], {})) if builders else []
    add("## BPS (branch-point success, per builder model)")
    add("")
    add("| builder | attempted | valid / expected | passed | BPS | complete | per-family |")
    add("|---|---|---|---|---|---|---|")
    for model in builders:
        row = payload["bps"][model]
        rate = f"{row['bps_rate']:.3f}" if row["bps_rate"] is not None else "n/a"
        summary = Counter(v for v in row["per_family"].values() if v not in {"no_image", "invalid"})
        add(
            f"| {model} | {row['attempted']} | {row['valid']}/{row['expected']} | {row['passed']} | {rate} | {row['complete']} | "
            f"pass={summary['pass']} fail={summary['fail']} no_image={row['no_image']} invalid={row['invalid']} missing={row['missing']} |"
        )
    add("")
    add("## Canonical reference coverage (all selected families)")
    add("")
    add("| maintainer | valid / expected | joint pass | invalid | missing | complete |")
    add("|---|---|---|---|---|---|")
    for model, row in payload["reference_coverage"]["per_maintainer"].items():
        add(f"| {model} | {row['valid']}/{row['expected']} | {row['passed']} | {row['invalid']} | {row['missing']} | {row['complete']} |")
    add("")
    add("## Builder-by-maintainer matrix A(B,M) = family-macro joint accuracy")
    add("")
    header = "| builder | " + " | ".join(f"A(B, {m})" for m in maintainers) + " | FMA(B) |"
    add(header)
    add("|---|" + "---|" * (len(maintainers) + 1))
    for model in builders:
        row = payload["matrix"][model]
        cells = []
        for maintainer in maintainers:
            entry = row.get(maintainer) or {}
            value = entry.get("family_macro")
            text = f"{value:.3f}" if value is not None else "n/a"
            text += f" ({entry.get('cells', 0)}/{entry.get('expected_cells', 0)} valid)"
            if not entry.get("complete"):
                text += " incomplete"
            cells.append(text)
        fma = payload["fma"].get(model)
        fma_text = f"{fma:.3f}" if fma is not None else "n/a"
        add(f"| {model} | " + " | ".join(cells) + f" | **{fma_text}** |")
    add("")
    add("## Per-builder per-family artifact situation + cross outcomes")
    add("")
    for model in builders:
        add(f"### builder {model}")
        add("")
        add("| family | rounds | BPS | tokens | repo vs gold (Δ/+/-) | cross cells pass/total |")
        add("|---|---|---|---|---|---|")
        for task_id in sorted(payload["detail"].get(model, {})):
            item = payload["detail"][model][task_id]
            stats = item.get("repo_stats") or {}
            delta = (
                f"{stats.get('changed_count', '')}/{stats.get('added_count', '')}/"
                f"{stats.get('deleted_count', '')}"
                if stats
                else "-"
            )
            cross = (
                f"{item['cross_branch_pass']}/{item['cross_branch_cells']}"
                if item["cross_branch_cells"]
                else "-"
            )
            add(
                f"| {task_id} | {item['rounds']} | {item['status']} | "
                f"{item.get('usage_total_tokens') or ''} | {delta} | {cross} |"
            )
        add("")
    if payload["rf"]:
        add("## RF (token friction; equal-maintainer family-macro paired ratios)")
        add("")
        add("| builder | RF | paired / eligible cells | coverage | complete |")
        add("|---|---|---|---|---|")
        for model, entry in payload["rf"].items():
            value = f"{entry['value']:.3f}" if entry["value"] is not None else "n/a"
            coverage = f"{entry['coverage']:.1%}" if entry["coverage"] is not None else "n/a"
            add(f"| {model} | {value} | {entry['paired_cells']}/{entry['eligible_cells']} | {coverage} | {entry['complete']} |")
    (metrics_dir / "REPORT.md").write_text("\n".join(lines) + "\n", encoding="utf-8")


# -------------------------------------------------------------------------- main
def load_reference_results(
    directory: Path, panel: list[str], protocol: dict[str, Any],
) -> dict[tuple[str, str], dict[str, Any]]:
    """Import a declared, budget-matched standalone reference maintenance run."""
    config = json.loads((directory / "config.json").read_text(encoding="utf-8"))
    declared = json.loads((directory / "protocol.json").read_text(encoding="utf-8"))
    model = config["model"]
    if model not in panel or config.get("scope") != "maintenance":
        raise ValueError(f"reference run {directory} is not a maintenance run for the fixed panel")
    if declared.get("harness", {}).get("name") != protocol.get("harness", {}).get("name"):
        raise ValueError(f"reference run {directory} has a different harness")
    for key, value in protocol.get("budget", {}).items():
        if key != "round_agent_timeout_sec" and declared.get("budget", {}).get(key) != value:
            raise ValueError(f"reference run {directory} has a different budget: {key}")
    reference = {}
    for result in (directory / "tasks").glob("*/result.json"):
        payload = json.loads(result.read_text(encoding="utf-8"))
        reference[(model, result.parent.name)] = {
            "model": model,
            "ok": payload.get("status") in {"pass", "fail"},
            "joint": (payload.get("verifier") or {}).get("joint_reward"),
            "usage": payload.get("usage") or {},
            "status": payload.get("status"),
        }
    return reference


def reference_results(exp_dir: Path, panel: list[str]) -> dict[tuple[str, str], dict[str, Any]]:
    return {
        (model, path.parent.name): json.loads(path.read_text(encoding="utf-8"))
        for model in panel
        for path in (exp_dir / "reference" / quote(model, safe="") / "tasks").glob("*/result.json")
    }


def _assignment_map(values: list[str], flag: str) -> dict[str, str]:
    result: dict[str, str] = {}
    for value in values:
        model, separator, target = value.partition("=")
        if not separator or not model.strip() or not target.strip():
            raise SystemExit(f"{flag} expects MODEL=VALUE")
        result[model.strip()] = target.strip()
    return result


def _model_ids(args: argparse.Namespace) -> list[str]:
    values = []
    for group in (args.models, args.maintainers):
        values.extend(x.strip() for x in (group or "").split(",") if x.strip())
    return sorted(set(values))


def _load_runtime_config(args: argparse.Namespace) -> tuple[dict[str, Any], dict[str, str]]:
    model_api_env = _assignment_map(args.model_api_env, "--model-api-env")
    model_provider = _assignment_map(args.model_provider, "--model-provider")
    model_sdk = _assignment_map(args.model_sdk, "--model-sdk")
    default_api_env = parse_env_file(args.api_env) if any(m not in model_api_env for m in _model_ids(args)) else {}
    sandbox_env = parse_env_file(args.sandbox_env)
    endpoint = args.endpoint or default_api_env.get("MODEL_BASE_URL") or default_api_env.get("OPENAI_BASE_URL")
    api_key = default_api_env.get("API_KEY") or default_api_env.get("OPENAI_API_KEY")
    token = sandbox_env.get("TCLOUD_SANDBOX_TOKEN")
    base_url = sandbox_env.get("TCLOUD_SANDBOX_BASE_URL")
    cluster = sandbox_env.get("TCLOUD_SANDBOX_CLUSTER", "arsenal-hk-acs")
    owner = (
        sandbox_env.get("TCLOUD_SANDBOX_OWNER_LIST", "").split(",")[0].strip()
        # sandbox owner must come from TCLOUD_SANDBOX_OWNER_LIST
    )
    if not (token and base_url):
        raise SystemExit("missing sandbox environment values")
    model_runtime: dict[str, dict[str, str]] = {}
    for model in _model_ids(args):
        env_path = Path(model_api_env.get(model, args.api_env))
        api_env = parse_env_file(env_path)
        model_endpoint = (model_provider.get(model)
                          or (args.endpoint if model not in model_api_env else None)
                          or api_env.get("MODEL_BASE_URL") or api_env.get("OPENAI_BASE_URL"))
        model_key = api_env.get("API_KEY") or api_env.get("OPENAI_API_KEY")
        if not (model_endpoint and model_key):
            raise SystemExit(f"missing API endpoint or key for model {model!r} in {env_path}")
        model_runtime[model] = {
            "sdk": model_sdk.get(model, ""),
            "endpoint": model_endpoint,
            "api_key": model_key,
            "provider": api_env.get("MODEL_PROVIDER", model_endpoint),
            "api_env": str(env_path),
        }
    if not (endpoint and api_key):
        if model_runtime:
            first = next(iter(model_runtime.values()))
            endpoint, api_key = first["endpoint"], first["api_key"]
        else:
            raise SystemExit("missing API endpoint or key")
    binding = base.load_binding(args.binding_file, args.binding_dir)
    return {
        "endpoint": endpoint,
        "api_key": api_key,
        "base_url": base_url,
        "token": token,
        "cluster": cluster,
        "owner": owner,
        "model_runtime": model_runtime,
    }, binding


def _select_roster(args: argparse.Namespace) -> list[dict[str, Any]]:
    roster = builder_roster()
    if args.task_ids:
        wanted = {x for x in args.task_ids.split(",") if x}
        roster = [b for b in roster if b["task_id"] in wanted]
    elif args.families:
        wanted = {x for x in args.families.split(",") if x}
        roster = [
            b
            for b in roster
            if b["task_id"] in wanted
            or b.get("task_family") in wanted
            or b.get("fork_group_id") in wanted
            or base_family_name(b) in wanted
        ]
    if not roster:
        raise SystemExit("no builder families selected")
    return roster


def _exp_dir(args: argparse.Namespace) -> Path:
    if args.exp_dir is not None:
        return args.exp_dir.resolve()
    name = f"fullproto-{args.tag or 'panel'}"
    return (args.output_root / name).resolve()


def _run_dict(exp_dir: Path, runtime: dict[str, Any], args: argparse.Namespace) -> dict[str, Any]:
    return {
        "exp_dir": exp_dir,
        "builder_dir": exp_dir / "builder",
        "maintainer_dir": exp_dir / "maintainer",
        "metrics_dir": exp_dir / "metrics",
        "endpoint": runtime["endpoint"],
        "api_key": runtime["api_key"],
        "model_runtime": runtime["model_runtime"],
        "cluster": runtime["cluster"],
        "owner": runtime["owner"],
        "ttl": args.ttl,
    }


def _write_protocol(exp_dir: Path, phase: str, models: list[str], roster: list[dict[str, Any]], args: argparse.Namespace) -> None:
    path = exp_dir / "protocol.json"
    protocol: dict[str, Any] = {}
    if path.is_file():
        protocol = json.loads(path.read_text(encoding="utf-8"))
        if protocol.get("schema_version") != PROTOCOL_SCHEMA:
            raise ValueError("incompatible experiment protocol; use a new --exp-dir")
    budget = {key: getattr(args, key) for key in (
        "max_output_tokens", "max_agent_steps", "agent_timeout_sec",
        "round_agent_timeout_sec", "tool_timeout_sec", "api_timeout_sec", "api_retry_delays_sec",
    )}
    if protocol and protocol["budget"] != budget:
        raise ValueError("experiment budget changed; use a new --exp-dir")
    if protocol and set(protocol["dataset_families"]) != {b["task_id"] for b in roster}:
        raise ValueError("experiment family set changed; use a new --exp-dir")
    if protocol.get("release_root", str(args.release_root.resolve())) != str(args.release_root.resolve()):
        raise ValueError("experiment dataset root changed; use a new --exp-dir")
    harness = {"name": base.HARNESS_NAME if args.maintainer_framework == "shell"
               else f"harbor:{args.maintainer_framework}"}
    if protocol and protocol["harness"] != harness:
        raise ValueError("maintainer framework changed; use a new --exp-dir")
    if not protocol:
        protocol = {
            "schema_version": PROTOCOL_SCHEMA,
            "release_root": str(args.release_root.resolve()),
            "experiment": exp_dir.name,
            "harness": harness,
            "budget": budget,
            "sandbox": {
                "concurrency": args.concurrency,
                "sandbox_retries": args.sandbox_retries,
                "sandbox_backoff_sec": args.sandbox_backoff_sec,
                "ttl_sec": args.ttl,
                "ready_timeout_sec": args.ready_timeout_sec,
                "round_sandbox_strategy": args.sandbox_strategy,
            },
            "bps_judge": "final repository passes every shipped round suite in the retained prefix",
            "maintainer_condition": (
                "fresh workspace overlaid with the builder artifact; fresh context; "
                "no builder trajectory and no sibling branches"
            ),
            "models": {"k_steps": [], "kplus1": []},
            "timeline": {},
            "dataset_families": [b["task_id"] for b in roster],
        }
    sandbox_decl = protocol.setdefault("sandbox", {})
    sandbox_decl.setdefault("round_sandbox_strategy", "per-round")
    if sandbox_decl["round_sandbox_strategy"] != args.sandbox_strategy:
        history = sandbox_decl.setdefault("round_sandbox_strategy_history", [])
        if args.sandbox_strategy not in history:
            history.append(args.sandbox_strategy)
    declared_panel = sorted({m.strip() for m in (args.maintainers or "").split(",") if m.strip()})
    panel = protocol["models"]["kplus1"]
    if declared_panel:
        if panel and set(panel) != set(declared_panel):
            raise ValueError("maintainer panel changed; use a new --exp-dir")
        panel = declared_panel
    if phase == "kplus1":
        if panel and not set(models) <= set(panel):
            raise ValueError("models outside the fixed maintainer panel; use a new --exp-dir")
        panel = panel or sorted(set(models))
    else:
        protocol["models"][phase] = sorted(set(protocol["models"].get(phase, [])) | set(models))
    protocol["models"]["kplus1"] = panel
    specs = protocol.setdefault("builder_systems", {})
    if phase == "k_steps":
        declared = builder_systems(_model_ids(args), args.frameworks)
        for system in models:
            spec = declared.get(system, {"model": system, "framework": "shell"})
            spec["version"] = args.agent_versions.get(spec["framework"])
            if system in specs and specs[system] != spec:
                raise ValueError(f"builder framework version changed for {system}; use a new --exp-dir")
            specs[system] = spec
    evaluator = {"framework": args.maintainer_framework,
                 "version": args.agent_versions.get(args.maintainer_framework)}
    if "maintainer_agent" in protocol and protocol["maintainer_agent"] != evaluator:
        raise ValueError("maintainer framework version changed; use a new --exp-dir")
    protocol["maintainer_agent"] = evaluator
    protocol["agent_limits"] = {
        "shell": "budget fields apply to the shell tool loop",
        "harbor": "agent wall-time applies; other limits use the installed Harbor agent defaults",
        "setup_timeout_sec": args.agent_setup_timeout_sec,
    }
    api_env_map = _assignment_map(args.model_api_env, "--model-api-env")
    provider_map = _assignment_map(args.model_provider, "--model-provider")
    routes = protocol.get("model_routes", {})
    for model in _model_ids(args):
        env_path = Path(api_env_map.get(model, args.api_env))
        values = parse_env_file(env_path)
        routes[model] = {
            "provider": provider_map.get(model)
            or (args.endpoint if model not in api_env_map else None)
            or values.get("MODEL_PROVIDER")
            or values.get("MODEL_BASE_URL")
            or values.get("OPENAI_BASE_URL"),
            "api_env": str(env_path),
        }
    protocol["model_routes"] = routes
    protocol["timeline"][f"last_{phase}"] = time.strftime("%Y-%m-%dT%H:%M:%S")
    # write atomically: concurrent phases (one arm per model) each refresh this
    # declaration, and a truncated read would kill the arm that read it.
    payload = json.dumps(protocol, indent=2, sort_keys=True) + "\n"
    tmp_path = path.with_suffix(".json.tmp")
    tmp_path.write_text(payload, encoding="utf-8")
    os.replace(tmp_path, path)


async def _open_client(args: argparse.Namespace, runtime: dict[str, Any]) -> TCloudClient:
    client = TCloudClient(
        runtime["base_url"],
        runtime["token"],
        runtime["cluster"],
        [runtime["owner"]],
        timeout_seconds=float(args.ttl + 600),
    )
    await client.__aenter__()
    return client


async def phase_build(args: argparse.Namespace) -> int:
    """Part 1 -- specified model(s) run the K-step prefix trajectories."""
    models = [m.strip() for m in args.models.split(",") if m.strip()]
    if not models:
        raise SystemExit("--models is required")
    runtime, binding = _load_runtime_config(args)
    systems = builder_systems(models, args.frameworks)
    roster = _select_roster(args)
    exp_dir = _exp_dir(args)
    (exp_dir / "builder").mkdir(parents=True, exist_ok=True)
    run = _run_dict(exp_dir, runtime, args)
    run["builder_systems"] = systems
    _write_protocol(exp_dir, "k_steps", list(systems), roster, args)
    existing = existing_builder_records(run["builder_dir"])
    jobs = builder_phase_jobs(roster, list(systems), existing)
    print(
        f"phase K-steps | models={models} families={len(roster)} "
        f"frameworks={args.frameworks} pending={len(jobs)} (resume-skips {len(systems) * len(roster) - len(jobs)})"
    )
    client = await _open_client(args, runtime)
    try:
        if not jobs:
            print("nothing to do; every selected model/family trajectory is complete")
            return 0
        progress = base.tqdm(total=len(jobs), desc="builder K-step (BPS)", ncols=120) if args.progress else None
        try:
            results = await run_stage_builder(jobs, run, client, binding, args, progress, existing)
        finally:
            if progress:
                progress.close()
        return int(any(results[m][b["task_id"]].get("status") not in {"pass", "fail"} for m, b in jobs))
    finally:
        await client.__aexit__(None, None, None)


async def phase_maintain(args: argparse.Namespace) -> int:
    """Part 2 -- specified model(s) attempt ALL released K+1 branches on every
    BPS-successful builder artifact recorded in the experiment directory."""
    exp_dir = _exp_dir(args)
    protocol = json.loads((exp_dir / "protocol.json").read_text(encoding="utf-8"))
    models = [m.strip() for m in (args.models or ",".join(protocol["models"]["kplus1"])).split(",") if m.strip()]
    if not models:
        raise SystemExit("--models is required")
    args = argparse.Namespace(**{**vars(args), "models": ",".join(models)})
    runtime, binding = _load_runtime_config(args)
    roster = _select_roster(args)
    if not (exp_dir / "builder").is_dir():
        raise SystemExit(
            f"no K-step results under {exp_dir}; run the build phase first"
        )
    (exp_dir / "maintainer").mkdir(parents=True, exist_ok=True)
    run = _run_dict(exp_dir, runtime, args)
    _write_protocol(exp_dir, "kplus1", models, roster, args)
    existing_builders = existing_builder_records(run["builder_dir"])
    print(
        f"phase K+1 | maintainer models={models} "
        f"builder artifacts available from models={sorted(existing_builders)}"
    )
    cells = existing_maintainer_cells(run["maintainer_dir"])
    jobs = maintainer_phase_jobs(existing_builders, roster, models, binding, cells)
    print(f"pending maintainer cells={len(jobs)} (resume-skips {len(cells)})")
    client = await _open_client(args, runtime)
    try:
        if not jobs:
            print("nothing to do; all requested cross cells already have a verdict")
            return 0
        progress = base.tqdm(total=len(jobs), desc="maintainer K+1 cells", ncols=120) if args.progress else None
        try:
            results = await run_stage_maintainer(jobs, run, client, args, progress)
        finally:
            if progress:
                progress.close()
        return int(any(not valid_cell(results.get((j["builder_model"], j["maintainer"],
                       j["task_id"], j["branch_cfg"]["task_id"]))) for j in jobs))
    finally:
        await client.__aexit__(None, None, None)


async def phase_reference(args: argparse.Namespace) -> int:
    """Use the same maintenance executor and budget on reference repositories."""
    exp_dir = _exp_dir(args)
    protocol = json.loads((exp_dir / "protocol.json").read_text(encoding="utf-8"))
    panel = protocol["models"]["kplus1"]
    models = [m.strip() for m in (args.models or ",".join(panel)).split(",") if m.strip()]
    args = argparse.Namespace(**{**vars(args), "models": ",".join(models)})
    if not panel or not set(models) <= set(panel):
        raise ValueError("reference models must belong to the fixed maintainer panel")
    roster = _select_roster(args)
    _write_protocol(exp_dir, "kplus1", models, roster, args)
    runtime, binding = _load_runtime_config(args)
    run = _run_dict(exp_dir, runtime, args)
    results = reference_results(exp_dir, panel)
    for directory in args.reference_runs_dir:
        imported = load_reference_results(directory, panel, protocol)
        for (model, branch), result in imported.items():
            if valid_cell(result) and not valid_cell(results.get((model, branch))):
                target = exp_dir / "reference" / quote(model, safe="") / "tasks" / branch
                preserve_previous_receipt(target / "result.json")
                base.write_task_result(target, result)
                results[(model, branch)] = result
    jobs = [(model, builder, package) for builder in roster
            for package in family_maintenance_packages(builder) for model in models
            if not valid_cell(results.get((model, package.name)))]
    print(f"reference | fixed panel={models} pending={len(jobs)}")
    if not jobs:
        return 0
    semaphore = asyncio.Semaphore(args.concurrency)
    client = await _open_client(args, runtime)
    progress = base.tqdm(total=len(jobs), desc="reference K+1 cells", ncols=120) if args.progress else None

    async def work(model: str, builder: dict[str, Any], package: Path) -> None:
        out_dir = exp_dir / "reference" / quote(model, safe="") / "tasks" / package.name
        image = binding.get(package.name)
        if image is None:
            result = {"ok": False, "error": "no runtime image binding", "joint": None}
            preserve_previous_receipt(out_dir / "result.json")
            base.write_task_result(out_dir, result)
        else:
            async with semaphore:
                result = await maintain_cell(
                    builder_model="reference", maintainer_model=model, builder=builder,
                    branch_package=package, artifact_archive=None, run=run,
                    client=client, image=image, args=args, out_dir=out_dir,
                )
        results[(model, package.name)] = result
        if progress is not None:
            progress.update(1)

    try:
        await asyncio.gather(*(work(*job) for job in jobs))
    finally:
        if progress is not None:
            progress.close()
        await client.__aexit__(None, None, None)
    return int(any(not valid_cell(results[(m, p.name)]) for m, _, p in jobs))


async def phase_run(args: argparse.Namespace) -> int:
    build_status = await phase_build(args)
    panel_args = argparse.Namespace(**vars(args))
    panel_args.models = args.maintainers
    maintain_status = await phase_maintain(panel_args)
    reference_status = await phase_reference(panel_args)
    metrics_status = phase_metrics(args)
    return int(any((build_status, maintain_status, reference_status, metrics_status)))


def phase_metrics(args: argparse.Namespace) -> int:
    exp_dir = _exp_dir(args)
    roster = _select_roster(args)
    run = _run_dict(
        exp_dir,
        {"endpoint": "", "api_key": "", "base_url": "", "token": "", "cluster": "", "owner": "", "model_runtime": {}},
        args,
    )
    protocol = json.loads((exp_dir / "protocol.json").read_text(encoding="utf-8"))
    builder_results = existing_builder_records(exp_dir / "builder")
    builder_results = {m: builder_results.get(m, {}) for m in protocol["models"]["k_steps"]}
    cells = existing_maintainer_cells(exp_dir / "maintainer")
    maintainer_models = protocol["models"]["kplus1"]
    reference = reference_results(exp_dir, maintainer_models)
    for directory in args.reference_runs_dir:
        reference.update(load_reference_results(directory, maintainer_models, protocol))
    branches = {b["task_id"]: [p.name for p in family_maintenance_packages(b)] for b in roster}
    payload = metrics_report(roster, builder_results, cells, maintainer_models, branches, reference)
    write_metrics_files(payload, run)
    print(f"metrics written to {exp_dir / 'metrics' / 'REPORT.md'}")
    return 0 if payload["complete"] else 1


def _add_common(parser: argparse.ArgumentParser, require_models: bool = True) -> None:
    parser.add_argument("--release-root", type=Path, default=Path(__file__).resolve().parent.parent,
                        help="dataset root containing harbor/builder_tasks and harbor/maintenance_tasks")
    parser.add_argument("--models", "--model", required=require_models, help="comma-separated model ids for this phase")
    parser.add_argument("--maintainers", help="fixed maintainer panel, comma-separated; saved in the experiment")
    parser.add_argument("--frameworks", type=lambda s: list(dict.fromkeys(framework_name(n.strip()) for n in s.split(","))),
                        default="shell", help="builder frameworks: shell,opencode,sweagent (comma-separated)")
    parser.add_argument("--maintainer-framework", type=framework_name, default="shell",
                        help="one fixed framework for all k+1 and reference models")
    parser.add_argument("--agent-version", action="append", default=[], metavar="FRAMEWORK=VERSION")
    parser.add_argument("--harbor-python", type=Path, default=Path(DEFAULT_PYTHON),
                        help="Python environment containing Harbor 0.16.1 (Python 3.12+)")
    parser.add_argument("--agent-setup-timeout-sec", type=int, default=1800)
    parser.add_argument("--dry-run", action="store_true", help="check local adapters and count jobs, without APIs or sandboxes")
    parser.set_defaults(agent_versions={})
    parser.add_argument("--api-env", type=Path, default=DEFAULT_API_ENV)
    parser.add_argument("--model-api-env", action="append", default=[], metavar="MODEL=FILE",
                        help="use a different API env file for one model; repeatable")
    parser.add_argument("--model-sdk", action="append", default=[], metavar="MODEL=NPM_PACKAGE",
                        help="opencode provider SDK for one model, e.g. MODEL=@ai-sdk/anthropic")
    parser.add_argument("--model-provider", action="append", default=[], metavar="MODEL=URL",
                        help="override one model's OpenAI-compatible provider base URL; repeatable")
    parser.add_argument("--sandbox-env", type=Path, default=DEFAULT_SANDBOX_ENV)
    parser.add_argument("--endpoint")
    parser.add_argument("--binding-file", type=Path, action="append", default=[DEFAULT_BINDING])
    parser.add_argument("--binding-dir", type=Path, action="append", default=[])
    parser.add_argument("--exp-dir", type=Path, help="shared experiment dir (default: <output-root>/fullproto-<tag>)")
    parser.add_argument("--output-root", type=Path, default=paths.OUTPUT_ROOT)
    parser.add_argument("--tag", default="panel")
    parser.add_argument("--task-ids")
    parser.add_argument("--families")
    parser.add_argument("--concurrency", type=int, default=6)
    parser.add_argument("--sandbox-retries", type=int, default=2)
    parser.add_argument("--sandbox-backoff-sec", type=int, default=30)
    parser.add_argument("--ready-timeout-sec", type=int, default=300)
    parser.add_argument("--agent-timeout-sec", type=int, default=7200)
    parser.add_argument("--round-agent-timeout-sec", type=int, default=7200)
    parser.add_argument("--max-agent-steps", type=int, default=60, help="shell framework only")
    parser.add_argument("--tool-timeout-sec", type=int, default=900)
    parser.add_argument("--verifier-timeout-sec", type=int, default=3600)
    parser.add_argument("--max-output-tokens", type=int, default=12000)
    parser.add_argument("--api-timeout-sec", type=int, default=300)
    parser.add_argument("--api-retry-delays-sec", nargs="*", type=int, default=[10, 30, 60])
    parser.add_argument("--ttl", type=int, default=10800)
    parser.add_argument(
        "--sandbox-strategy",
        choices=("per-round", "per-family"),
        default="per-round",
        help="builder K steps: one sandbox per round (pristine container each round) "
        "or one workspace for all rounds (continuous builder session)",
    )
    parser.add_argument("--progress", action="store_true", default=True)
    parser.add_argument("--no-progress", dest="progress", action="store_false")
    parser.add_argument("--reference-runs-dir", type=Path, action="append", default=[],
                        help="reuse a budget-matched reference run; repeat for each panel model")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description=__doc__,
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    sub = parser.add_subparsers(dest="command", required=True)
    p_run = sub.add_parser("run", help="build -> fixed panel maintain -> reference -> metrics")
    _add_common(p_run)
    p_run.set_defaults(func=lambda args: asyncio.run(phase_run(args)))
    p_build = sub.add_parser("build", help="Part 1: model(s) run the K-step prefixes (BPS)")
    _add_common(p_build)
    p_build.set_defaults(func=lambda args: asyncio.run(phase_build(args)))
    p_maint = sub.add_parser("maintain", help="Part 2: model(s) attempt all K+1 branches on every successful artifact")
    _add_common(p_maint, require_models=False)
    p_maint.set_defaults(func=lambda args: asyncio.run(phase_maintain(args)))
    p_ref = sub.add_parser("reference", help="fixed panel on reference repositories for RF")
    _add_common(p_ref, require_models=False)
    p_ref.set_defaults(func=lambda args: asyncio.run(phase_reference(args)))
    p_metrics = sub.add_parser("metrics", help="aggregate BPS / A(B,M) matrix / FMA / RF and write REPORT.md")
    _add_common(p_metrics, require_models=False)
    p_metrics.set_defaults(func=phase_metrics)
    return parser


def main(argv: list[str] | None = None) -> int:
    global RELEASE
    parser = build_parser()
    args = parser.parse_args(argv)
    RELEASE = args.release_root.resolve()
    base.RELEASE = RELEASE
    args.agent_versions = {framework_name(k): v for k, v in _assignment_map(args.agent_version, "--agent-version").items()}
    if args.concurrency < 1 or args.sandbox_retries < 0:
        parser.error("--concurrency must be positive and --sandbox-retries nonnegative")
    if args.command == "run" and not (args.maintainers and args.maintainers.strip(", ")):
        parser.error("run requires --maintainers to declare the fixed panel")
    if args.command != "metrics" and (
            set(args.frameworks + [args.maintainer_framework])
            & {"opencode", "swe-agent", "terminus-2"}):
        # harbor + LiteLLM cold imports take ~15s alone and can exceed a minute when
        # several launches start together on a shared filesystem
        check = subprocess.run([str(args.harbor_python), str(WORKER), "--check"],
                               capture_output=True, text=True, timeout=300)
        if check.returncode:
            parser.error(f"Harbor adapters unavailable in {args.harbor_python}: {check.stderr[-1000:]}")
        print(check.stdout.strip())
    if args.dry_run:
        roster = _select_roster(args)
        branches = sum(len(family_maintenance_packages(b)) for b in roster)
        systems = builder_systems([m.strip() for m in (args.models or "").split(",") if m.strip()], args.frameworks)
        panel = [m.strip() for m in (args.maintainers or "").split(",") if m.strip()]
        print(json.dumps({"builder_systems": systems, "builder_jobs": len(roster) * len(systems),
                          "maintainer_framework": args.maintainer_framework,
                          "fork_jobs_max": branches * len(systems) * len(panel),
                          "reference_jobs_max": branches * len(panel)}, indent=2))
        return 0
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
