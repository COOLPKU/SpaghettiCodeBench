#!/usr/bin/env python3
"""SpaghettiCodeBench v4 evaluation runner.

Runs the released v4 Harbor task packages against an
OpenAI-compatible chat model on TCloud sandboxes, with real-time progress,
per-task logs, configurable concurrency and sandbox retry/backoff.

Typical usage (defaults match this workspace):

    python3 runner/run_spaghetticodebench.py --model deepseek-v4-flash-0731

Full help:  python3 runner/run_spaghetticodebench.py --help
"""
from __future__ import annotations

import argparse
import difflib
import asyncio
import atexit
import gzip
import hashlib
import json
import math
import os
import re
import secrets
import shlex
import shutil
import signal
import subprocess
import sys
import tarfile
import tempfile
import time
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Callable, Optional

try:
    import tomllib
except ModuleNotFoundError:  # python < 3.11
    import tomli as tomllib  # type: ignore

try:
    from tqdm import tqdm
except ImportError:  # pragma: no cover
    tqdm = None  # type: ignore

from tcloud_client import (
    TCloudClient,
    TCloudError,
    parse_env_file,
    sandbox_names,
)
from tool_agent import run_agent
import paths  # noqa: E402  (release-relative paths)

RELEASE = Path(__file__).resolve().parent.parent
DEFAULT_API_ENV = paths.API_ENV
DEFAULT_SANDBOX_ENV = paths.SANDBOX_ENV
DEFAULT_OUTPUT_ROOT = paths.OUTPUT_ROOT

SCHEMA = "spaghetticodebench.runner.task_result.v1"
HARNESS_NAME = "spaghetticodebench_shell_tool_agent_v1"
PROTOCOL_SCHEMA = "spaghetticodebench.run_protocol.v1"
DEFAULT_MAX_OUTPUT_TOKENS = 12000
IGNORED_PATH_PARTS = {"__pycache__", ".git", ".pytest_cache", ".venv", "node_modules", "dist", "build"}
IGNORED_SUFFIXES = (".pyc", ".pyo", ".egg-info")


# --------------------------------------------------------------------------- files
def toml_load(path: Path) -> dict[str, Any]:
    try:
        return tomllib.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise TCloudError(f"cannot parse {path}: {error}") from error


def sha256_file(path: Path) -> str:
    digest = hashlib_sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def hashlib_sha256() -> Any:
    import hashlib

    return hashlib.sha256()


def sha256_tree(root: Path) -> str:
    """Deterministic content hash over the tree, ignoring generated files."""
    import hashlib

    digest = hashlib.sha256()
    for path in sorted(root.rglob("*"), key=lambda path: os.fsencode(path.relative_to(root).as_posix())):
        if path.is_symlink():
            continue
        if not path.is_file():
            continue
        rel = path.relative_to(root).as_posix()
        if any(part in IGNORED_PATH_PARTS for part in path.parts) or rel.endswith(
            IGNORED_SUFFIXES
        ):
            continue
        digest.update(rel.encode("utf-8"))
        digest.update(b"\0")
        digest.update(sha256_file(path).encode("ascii"))
        digest.update(b"\n")
    return digest.hexdigest()


def remote_tree_sha_command(root: str = "/app") -> str:
    # Bash/coreutils are also available in the native images without Python.
    ignored = " -o ".join(f"-name {shlex.quote(part)}" for part in sorted(IGNORED_PATH_PARTS))
    suffixes = " -o ".join(f"-name {shlex.quote('*' + suffix)}" for suffix in IGNORED_SUFFIXES)
    program = (
        'set -euo pipefail; cd -- "$1"; '
        f"find . \\( {ignored} \\) -prune -o -type f ! \\( {suffixes} \\) -print0 | "
        "LC_ALL=C sort -z | "
        'while IFS= read -r -d "" path; do '
        'rel=${path#./}; sum=$(sha256sum < "$path"); '
        'printf "%s\\0%s\\n" "$rel" "${sum%% *}"; done | sha256sum | '
        '{ read -r digest rest; printf "%s\\n" "$digest"; }'
    )
    return f"bash -c {shlex.quote(program)} bash {shlex.quote(root)}"


def archive_tree(root: Path) -> Path:
    if not root.is_dir():
        raise TCloudError(f"source tree missing: {root}")
    temp = Path(tempfile.mkdtemp(prefix="rhb-runner-"))
    atexit.register(shutil.rmtree, temp, ignore_errors=True)
    archive = temp / "tree.tar.gz"
    # Deterministic bytes: a fixed gzip mtime and header keeps the archive
    # identity stable across runs for the same source tree.
    with archive.open("wb") as raw:
        with gzip.GzipFile(fileobj=raw, mode="wb", mtime=0, filename="") as gz:
            with tarfile.open(fileobj=gz, mode="w", format=tarfile.PAX_FORMAT) as handle:
                for path in sorted(root.rglob("*")):
                    if not (path.is_symlink() or path.is_dir() or path.is_file()):
                        raise TCloudError(f"unsupported source tree entry: {path}")
                    info = handle.gettarinfo(str(path), arcname=path.relative_to(root).as_posix())
                    info.uid = info.gid = info.mtime = 0
                    info.uname = info.gname = ""
                    if info.isfile():
                        with path.open("rb") as source:
                            handle.addfile(info, source)
                    else:
                        handle.addfile(info)
    return archive


def safe_extract(archive: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with tarfile.open(archive, "r:gz") as handle:
        handle.extractall(destination, filter="data")


def source_overlay_command(archive: Path) -> str:
    """Extract the owned archive only after its uploaded bytes match."""
    archive_sha = sha256_file(archive)
    return (
        "set -e; "
        f"printf '%s  %s\\n' {shlex.quote(archive_sha)} /tmp/overlay.tar.gz | sha256sum -c - && "
        "test -d /app && "
        "find /app -mindepth 1 -maxdepth 1 -exec rm -rf -- {} + && "
        "tar -xzf /tmp/overlay.tar.gz -C /app && rm -f /tmp/overlay.tar.gz"
    )


def native_rebuild_command(task_id: str) -> str | None:
    """Rebuild source-dependent outputs using the qualified image's toolchain."""
    if task_id.startswith(("mt09-", "mt10-")):
        build = "/opt/venv/bin/python setup.py build_ext --inplace --force"
    elif task_id.startswith(("mt11-", "mt12-")):
        # Keep the existing msgspec runtime materialization convention.
        build = (
            "mv pyproject.toml pyproject.toml.runtime-build && "
            "ln -s src/msgspec msgspec && "
            "SETUPTOOLS_SCM_PRETEND_VERSION_FOR_MSGSPEC=0.21.1 "
            "/opt/venv/bin/python setup.py build_ext --inplace --force && "
            "rm msgspec && mv pyproject.toml.runtime-build pyproject.toml && "
            "printf '__version__ = \"0.21.1\"\\n__version_tuple__ = (0, 21, 1)\\n' >src/msgspec/_version.py"
        )
    elif task_id.startswith(("repair-minicc-", "v5-fork-043-sparse-pde-")):
        build = "make clean && make"
    elif task_id.startswith("repair-gomlops-"):
        build = "GOTOOLCHAIN=local GOPROXY=off go build -o gomlops ."
    else:
        return None
    return (
        "set -e; export PATH=/opt/venv/bin:/usr/local/go/bin:$PATH; "
        "export PYTHONPATH=/app:/app/src; cd /app; " + build
    )


# ------------------------------------------------------------------ task loading
def load_provenance(package: Path) -> dict[str, Any]:
    provenance = package / "provenance.json"
    if provenance.is_file():
        try:
            data = json.loads(provenance.read_text(encoding="utf-8"))
            if isinstance(data, dict):
                return data
        except (OSError, json.JSONDecodeError):
            pass
    return {}


def task_config(package: Path) -> dict[str, Any]:
    """Validate a task package and return its configuration record."""
    task_id = package.name
    required = {
        "instruction": package / "instruction.md",
        "task.toml": package / "task.toml",
        "tests/test.sh": package / "tests/test.sh",
        "tests/evaluator": package / "tests/evaluator",
        "environment/Dockerfile": package / "environment/Dockerfile",
        "environment/app": package / "environment/app",
    }
    missing = [name for name, path in required.items() if not path.exists()]
    if missing:
        raise TCloudError(f"{task_id}: missing required files: {', '.join(missing)}")
    toml = toml_load(package / "task.toml")
    environment = toml.get("environment") or {}
    agent_section = toml.get("agent") or {}
    verifier_section = toml.get("verifier") or {}
    provenance = load_provenance(package)
    return {
        "task_id": task_id,
        "package": package,
        "instruction": (package / "instruction.md").read_text(encoding="utf-8"),
        "source_image": environment.get("docker_image"),
        "workdir": environment.get("workdir", "/app"),
        "quota": {
            "cpu": int(environment.get("cpus", 1)),
            "memory": max(1, math.ceil(int(environment.get("memory_mb", 2048)) / 1024)),
            "disk": max(1, math.ceil(int(environment.get("storage_mb", 10240)) / 1024)),
        },
        "agent_timeout_sec": int(agent_section.get("timeout_sec", 1800)),
        "verifier_timeout_sec": int(verifier_section.get("timeout_sec", 1800)),
        "task_family": provenance.get("task_family"),
        "fork_group_id": provenance.get("fork_group_id"),
        "checkpoint": provenance.get("checkpoint"),
        "branch_kind": provenance.get("branch_kind"),
    }


def discover_tasks(scope: str) -> list[Path]:
    root = RELEASE / "harbor"
    directory = root / ("maintenance_tasks" if scope == "maintenance" else "builder_tasks")
    return sorted([directory / name for name in os.listdir(directory)], key=lambda p: p.name)


def load_binding(files: list[Path], directories: list[Path]) -> dict[str, str]:
    """task_id -> runtime_image from binding JSONs with a tasks[] array."""
    binding: dict[str, str] = {}
    candidates: list[Path] = []
    for directory in directories:
        if directory.is_dir():
            candidates.extend(sorted(directory.glob("*.json")))
    candidates.extend(files)
    if not candidates:
        raise SystemExit(paths.binding_hint())
    parsed = 0
    for path in candidates:
        if not path.is_file():
            continue
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        rows = data.get("tasks")
        if not isinstance(rows, list):
            continue
        parsed += 1
        for row in rows:
            if not isinstance(row, dict):
                continue
            task_id = row.get("task_id")
            image = row.get("runtime_image") or row.get("image")
            if isinstance(task_id, str) and isinstance(image, str):
                binding[task_id] = image
    if parsed == 0:
        raise SystemExit(paths.binding_hint())
    return binding


def match_family_filter(family_filter: list[str], cfg: dict[str, Any]) -> bool:
    if not family_filter:
        return True
    candidates = {
        cfg.get("task_family"),
        cfg.get("fork_group_id"),
        re.sub(r"^fork-\d+-", "", cfg.get("fork_group_id", "")),
    }
    return bool(candidates & set(family_filter))


# ---------------------------------------------------------------------- logging
class TaskLog:
    def __init__(self, path: Path) -> None:
        self.path = path
        self.handle = path.open("a", encoding="utf-8")

    def write(self, message: str) -> None:
        stamp = time.strftime("%Y-%m-%dT%H:%M:%S")
        self.handle.write(f"[{stamp}] {message}\n")
        self.handle.flush()

    def close(self) -> None:
        self.handle.close()


# --------------------------------------------------------------------- executor
async def run_one_task(
    cfg: dict[str, Any],
    image: str,
    run: dict[str, Any],
    client: TCloudClient,
    args: argparse.Namespace,
    logger: Callable[[str], None],
) -> dict[str, Any]:
    task_id = cfg["task_id"]
    task_dir: Path = run["task_dir"] / task_id
    # A completed cell keeps result.json; an incomplete cell from a crashed or
    # resumed run is restarted from a clean slate.
    shutil.rmtree(task_dir, ignore_errors=True)
    task_dir.mkdir(parents=True, exist_ok=True)
    log = TaskLog(task_dir / "task.log")
    log.write(f"task {task_id} start model={run['model']} image={image}")

    def emit_json(payload: dict[str, Any]) -> None:
        log.write("event " + json.dumps(payload, sort_keys=True, default=str)[:2000])

    prompt = task_dir / "prompt.md"
    role = (
        "You are a fresh-context repository maintainer.\n\n"
        "Repository root: /app (the only workspace you may touch).\n\n"
    )
    prompt.write_text(role + cfg["instruction"], encoding="utf-8")

    agent_timeout = min(args.agent_timeout_sec, cfg["agent_timeout_sec"] or args.agent_timeout_sec)
    verifier_timeout = max(args.verifier_timeout_sec, (cfg["verifier_timeout_sec"] or 1800) * 2 + 60)
    ttl = max(args.ttl, agent_timeout + verifier_timeout + 1800)

    outcome: dict[str, Any] = {
        "attempts": [],
        "status": "invalid",
        "invalid_reason": None,
        "destroyed": False,
    }
    last_error: str | None = None

    for attempt in range(1, args.sandbox_retries + 2):
        attempt_dir = task_dir / f"attempt-{attempt}"
        attempt_dir.mkdir(parents=True, exist_ok=True)
        safe = re.sub(r"[^A-Za-z0-9-]+", "-", task_id).strip("-")[:40]
        name = f"rhb-{safe}-{attempt}-{secrets.token_hex(4)}"
        evidence: dict[str, Any] = {
            "attempt": attempt,
            "sandbox": name,
            "created": False,
            "image": image,
        }
        try:
            existing = sandbox_names(await client.list())
            if name in existing:
                raise TCloudError(f"sandbox name already exists: {name}")
            payload = {
                "name": name,
                "nameZh": f"{name}-{secrets.token_hex(3)}-{int(time.time())}",
                "description": f"the v1 release {task_id} maintainer run",
                "image": image,
                "ttl": ttl,
                "env": {},
                "label": {"weizhipin.com/cluster": run["cluster"]},
                "quota": cfg["quota"],
                "ownerList": [run["owner"]],
            }
            (attempt_dir / "request_redacted.json").write_text(
                json.dumps(payload, indent=2, sort_keys=True) + "\n", encoding="utf-8"
            )
            log.write(f"attempt {attempt}: create sandbox {name} (image {image})")
            await client.create(payload)
            evidence["created"] = True
            await client.wait_ready(name, args.ready_timeout_sec)
            log.write(f"attempt {attempt}: sandbox ready")

            # Runtime probe: image tools only; source is staged below.
            probe_command = (
                "unset HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY http_proxy https_proxy "
                "all_proxy no_proxy; set -e; test -d /app; command -v bash sha256sum tar curl; "
                "test -s /app/go.mod -o -f /app/pyproject.toml -o -f /app/setup.py -o -f /app/main.go || true; "
                "ls -A /app | head -40"
            )
            probe = await client.exec(name, probe_command, timeout=120)
            (attempt_dir / "runtime_probe.stdout.log").write_text(
                str(probe.get("stdout", "")), encoding="utf-8"
            )
            (attempt_dir / "runtime_probe.stderr.log").write_text(
                str(probe.get("stderr", "")), encoding="utf-8"
            )
            if probe.get("exitCode") != 0:
                raise TCloudError("runtime probe failed inside sandbox")

            source = cfg["package"] / "environment/app"
            app_archive = archive_tree(source)
            await client.upload(name, app_archive, "/tmp/overlay.tar.gz")
            setup = await client.exec(name, source_overlay_command(app_archive), timeout=300)
            (attempt_dir / "overlay.stdout.log").write_text(
                str(setup.get("stdout", "")), encoding="utf-8"
            )
            (attempt_dir / "overlay.stderr.log").write_text(
                str(setup.get("stderr", "")), encoding="utf-8"
            )
            evidence["source_archive_sha256"] = sha256_file(app_archive)
            evidence["source_setup_exit_code"] = setup.get("exitCode")
            if setup.get("exitCode") != 0:
                raise TCloudError(f"source overlay failed exit={setup.get('exitCode')}")

            baseline_hash = sha256_tree(source)
            remote_hash = await client.exec(
                name, remote_tree_sha_command("/app"), timeout=180
            )
            remote_app_hash = str(remote_hash.get("stdout", "")).split()
            remote_app_hash = remote_app_hash[0] if remote_app_hash else ""
            evidence["baseline_app_tree_sha256"] = baseline_hash
            evidence["remote_app_tree_sha256"] = remote_app_hash
            evidence["app_tree_mismatch"] = remote_app_hash != baseline_hash
            if remote_hash.get("exitCode") != 0 or remote_app_hash != baseline_hash:
                raise TCloudError(
                    f"app tree identity check failed: local={baseline_hash} remote={remote_app_hash} "
                    f"exit={remote_hash.get('exitCode')}"
                )

            rebuild = native_rebuild_command(task_id)
            if rebuild is not None:
                built = await client.exec(name, rebuild, timeout=max(300, verifier_timeout))
                (attempt_dir / "native_rebuild.stdout.log").write_text(
                    str(built.get("stdout", "")), encoding="utf-8"
                )
                (attempt_dir / "native_rebuild.stderr.log").write_text(
                    str(built.get("stderr", "")), encoding="utf-8"
                )
                evidence["native_rebuild_exit_code"] = built.get("exitCode")
                if built.get("exitCode") != 0:
                    raise TCloudError(f"native source rebuild failed exit={built.get('exitCode')}")

            # Upload the task prompt and run the model agent (verifiers stay out).
            await client.upload(name, prompt, "/tmp/prompt.md")
            log.write(f"attempt {attempt}: agent start (model={run['model']})")

            async def execute_shell(command: str, timeout: int) -> dict[str, Any]:
                full = (
                    "unset HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY http_proxy https_proxy "
                    "all_proxy no_proxy; cd /app\n" + command
                )
                try:
                    result = await client.exec(
                        name, full, timeout=max(10, int(timeout)), response_timeout=None
                    )
                    return {
                        "exitCode": result.get("exitCode"),
                        "stdout": str(result.get("stdout", "")),
                        "stderr": str(result.get("stderr", "")),
                    }
                except TCloudError as error:
                    raise error
                except Exception as error:  # noqa: BLE001 - sandbox transport errors
                    raise TCloudError(
                        f"sandbox exec failed: {type(error).__name__}: {error}"
                    ) from error

            agent = await run_agent(
                endpoint=run["endpoint"],
                api_key=run["api_key"],
                model=run["model"],
                prompt=prompt.read_text(encoding="utf-8"),
                execute_shell=execute_shell,
                trajectory_path=attempt_dir / "agent.trajectory.jsonl",
                final_message_path=attempt_dir / "agent.final_message.txt",
                max_steps=args.max_agent_steps,
                max_output_tokens=args.max_output_tokens,
                api_timeout_sec=args.api_timeout_sec,
                api_retry_delays_sec=tuple(args.api_retry_delays_sec),
                tool_timeout_sec=args.tool_timeout_sec,
                total_timeout_sec=agent_timeout,
                on_event=lambda event: emit_json(event),
            )
            (attempt_dir / "agent.stderr.log").write_text("", encoding="utf-8")
            log.write(
                f"attempt {attempt}: agent done status={agent['status']} "
                f"steps={agent['steps']} tool_calls={agent['tool_calls']} "
                f"wall_ms={agent['wall_time_ms']} usage={json.dumps(agent['usage'])}"
            )
            evidence["agent"] = {k: v for k, v in agent.items() if k != "error"}
            if agent["error"] is not None:
                evidence["agent_error"] = agent["error"]
            if agent["status"] in {"api_error", "protocol_error"}:
                # Persistent model/provider failure: the sandbox itself is fine,
                # retrying the whole cell will not help.  Mark the cell invalid
                # (excluded per the SpaghettiCodeBench evaluation contract).
                outcome.update(
                    {
                        "attempt": attempt,
                        "attempts_total": args.sandbox_retries + 1,
                        "status": "invalid",
                        "invalid_reason": f"model invocation failed: status={agent['status']}",
                        "agent": {k: v for k, v in agent.items() if k != "error"},
                        "usage": agent["usage"],
                    }
                )
                last_error = outcome["invalid_reason"]
                break

            # Verifier: upload released public evaluators, then run test.sh.
            tests_archive = archive_tree(cfg["package"] / "tests")
            await client.upload(name, tests_archive, "/tmp/public-tests.tar")
            tests_setup = await client.exec(
                name,
                "set -e; "
                f"printf '%s  %s\\n' {shlex.quote(sha256_file(tests_archive))} /tmp/public-tests.tar | sha256sum -c - && "
                "rm -rf /tests /logs/verifier && mkdir -p /tests /logs/verifier && "
                "tar -xzf /tmp/public-tests.tar -C /tests && rm -f /tmp/public-tests.tar && "
                "chmod -R a+rX /tests",
                timeout=300,
            )
            if tests_setup.get("exitCode") != 0:
                raise TCloudError(f"verifier setup failed exit={tests_setup.get('exitCode')}")
            log.write(f"attempt {attempt}: verifier start (timeout={verifier_timeout}s)")
            verifier_command = (
                "unset HTTP_PROXY HTTPS_PROXY ALL_PROXY NO_PROXY http_proxy https_proxy "
                "all_proxy no_proxy; set -e; "
                'export PATH="/opt/venv/bin:$PATH"; '
                "cd /app && "
                "export VERIFIER_LOG_DIR=/logs/verifier REPOHEALTH_APP_DIR=/app; "
                "set +e; bash /tests/test.sh > /tmp/verifier.stdout 2> /tmp/verifier.stderr; "
                "rc=$?; set -e; echo VERIFIER_EXIT=$rc; "
                "echo '--- future ---'; cat /logs/verifier/future-reward.txt 2>/dev/null || true; "
                "echo '--- regression ---'; cat /logs/verifier/regression-reward.txt 2>/dev/null || true; "
                "echo '--- joint ---'; cat /logs/verifier/reward.txt 2>/dev/null || true"
            )
            verifier = await client.exec(
                name, verifier_command, timeout=verifier_timeout
            )
            (attempt_dir / "verifier.stdout.log").write_text(
                str(verifier.get("stdout", "")), encoding="utf-8"
            )
            (attempt_dir / "verifier.stderr.log").write_text(
                str(verifier.get("stderr", "")), encoding="utf-8"
            )
            if verifier.get("exitCode") != 0:
                # exec transport failed or wrapper crashed before markers
                raise TCloudError(
                    f"verifier exec failed exitCode={verifier.get('exitCode')}"
                )
            # pull the detailed role logs and reward files
            logs_archive = await client.exec(
                name,
                "tar -czf /tmp/verifier-logs.tar.gz -C /logs verifier",
                timeout=120,
            )
            if logs_archive.get("exitCode") != 0:
                raise TCloudError(f"verifier log archive failed exit={logs_archive.get('exitCode')}")
            await client.download(name, "/tmp/verifier-logs.tar.gz", attempt_dir / "verifier-logs.tar.gz")
            safe_extract(attempt_dir / "verifier-logs.tar.gz", attempt_dir / "verifier-logs")
            reward = parse_reward(verifier)
            evidence["verifier"] = reward
            log.write(
                f"attempt {attempt}: verifier done joint={reward['joint_reward']} "
                f"future={reward['future_reward']} regression={reward['regression_reward']} "
                f"exit={reward['verifier_exit']}"
            )
            # snapshot the final repository state
            workspace_archive = await client.exec(
                name,
                "tar -czf /tmp/workspace.tar.gz -C /app .",
                timeout=600,
            )
            if workspace_archive.get("exitCode") != 0:
                raise TCloudError(f"workspace archive failed exit={workspace_archive.get('exitCode')}")
            await client.download(name, "/tmp/workspace.tar.gz", attempt_dir / "workspace.tar.gz")

            if reward["verifier_exit"] is None or reward["joint_reward"] is None:
                raise TCloudError("verifier produced no reward markers")

            outcome.update(
                {
                    "attempt": attempt,
                    "attempts_total": args.sandbox_retries + 1,
                    "status": "pass" if reward["joint_reward"] == 1 else "fail",
                    "invalid_reason": None,
                    "verifier": reward,
                    "agent": {k: v for k, v in agent.items() if k != "error"},
                    "usage": agent["usage"],
                    "agent_wall_time_sec": round(agent["wall_time_ms"] / 1000.0, 3),
                }
            )
            outcome["attempts"].append(
                {"attempt": attempt, "sandbox": name, "ok": True, "verifier": reward}
            )
            last_error = None
            break
        except asyncio.CancelledError:
            raise
        except Exception as error:  # noqa: BLE001 - classify as infra failure
            last_error = f"{type(error).__name__}: {error}"
            evidence["error"] = last_error
            log.write(f"attempt {attempt} FAILED: {last_error}")
            outcome["attempts"].append(
                {"attempt": attempt, "sandbox": name, "ok": False, "error": last_error}
            )
            if attempt <= args.sandbox_retries:
                backoff = args.sandbox_backoff_sec * (2 ** (attempt - 1))
                log.write(f"attempt {attempt}: infra retry in {backoff}s")
                await asyncio.sleep(backoff)
                continue
            outcome.update(
                {
                    "attempt": attempt,
                    "attempts_total": args.sandbox_retries + 1,
                    "status": "invalid",
                    "invalid_reason": last_error,
                }
            )
        finally:
            if evidence.get("created"):
                try:
                    await client.destroy(name)
                    outcome["destroyed"] = await client.wait_destroyed(name) or True
                    log.write(f"attempt {attempt}: sandbox destroyed")
                except Exception as error:  # noqa: BLE001
                    log.write(f"attempt {attempt}: destroy error {error}")
                    outcome.setdefault("cleanup_error", str(error))
            (attempt_dir / "evidence.json").write_text(
                json.dumps(evidence, indent=2, sort_keys=True, default=str) + "\n",
                encoding="utf-8",
            )

    if last_error is not None and outcome["status"] == "invalid":
        outcome["invalid_reason"] = last_error
    # workspace diff versus the released checkpoint app
    outcome = write_workspace_diff(cfg, task_dir, outcome)
    log.write(
        f"task {task_id} finished status={outcome['status']} "
        f"invalid_reason={outcome.get('invalid_reason')}"
    )
    log.close()
    return outcome


def parse_reward(verifier: dict[str, Any]) -> dict[str, Any]:
    stdout = str(verifier.get("stdout", ""))
    exit_match = re.search(r"^VERIFIER_EXIT=(-?\d+)$", stdout, re.MULTILINE)

    def role_reward(role: str) -> Optional[int]:
        lines = stdout.splitlines()
        for index, line in enumerate(lines):
            if line.strip() != f"--- {role} ---":
                continue
            for candidate in lines[index + 1 :]:
                value = candidate.strip()
                if not value:
                    continue
                if value in {"1", "1.0"}:
                    return 1
                if value in {"0", "0.0"}:
                    return 0
                return None
        return None

    return {
        "verifier_exit": int(exit_match.group(1)) if exit_match else None,
        "future_reward": role_reward("future"),
        "regression_reward": role_reward("regression"),
        "joint_reward": role_reward("joint"),
    }


def write_workspace_diff(
    cfg: dict[str, Any], task_dir: Path, outcome: dict[str, Any]
) -> dict[str, Any]:
    baseline = cfg["package"] / "environment/app"
    # The finished workspace snapshot lives under the successful attempt dir.
    workspace_tar: Path | None = None
    if task_dir.is_dir():
        attempts = sorted(
            (task_dir / item).name for item in os.listdir(task_dir)
            if item.startswith("attempt-")
        )
        for attempt in reversed(attempts):
            candidate = task_dir / attempt / "workspace.tar.gz"
            if candidate.is_file():
                workspace_tar = candidate
                break
    if workspace_tar is None or not baseline.is_dir():
        outcome["workspace"] = None
        return outcome
    try:
        temp = Path(tempfile.mkdtemp(prefix="rhb-wsdiff-"))
        atexit.register(shutil.rmtree, temp, ignore_errors=True)
        safe_extract(workspace_tar, temp / "workspace")
        changed: list[str] = []
        added: list[str] = []
        deleted: list[str] = []
        base_files = {}
        for path in sorted(baseline.rglob("*")):
            if path.is_file() and not path.is_symlink():
                base_files[path.relative_to(baseline).as_posix()] = sha256_file(path)
        work_root = temp / "workspace"
        work_files = {}
        for path in sorted(work_root.rglob("*")):
            if path.is_file() and not path.is_symlink():
                rel = path.relative_to(work_root).as_posix()
                work_files[rel] = sha256_file(path)
                if rel not in base_files:
                    added.append(rel)
                elif base_files[rel] != work_files[rel]:
                    changed.append(rel)
        for rel in base_files:
            if rel not in work_files:
                deleted.append(rel)
        source_only = [
            rel
            for rel in changed + added
            if not any(part in IGNORED_PATH_PARTS for part in Path(rel).parts)
            and not rel.endswith(IGNORED_SUFFIXES)
        ]
        (task_dir / "changed_files.json").write_text(
            json.dumps(
                {
                    "changed": sorted(changed),
                    "added": sorted(added),
                    "deleted": sorted(deleted),
                    "source_changed": sorted(source_only),
                },
                indent=2,
            )
            + "\n",
            encoding="utf-8",
        )
        outcome["workspace"] = {
            "changed_count": len(changed),
            "added_count": len(added),
            "deleted_count": len(deleted),
            "source_changed": sorted(source_only),
        }
        # unified diff for readable source changes (capped)
        patch_lines: list[str] = []
        budget = 1_500_000
        for rel in sorted(changed):
            if len(patch_lines) * 80 > budget:
                patch_lines.append("... (patch truncated)")
                break
            base_path = baseline / rel
            work_path = work_root / rel
            try:
                with open(base_path, "r", encoding="utf-8", errors="replace") as handle:
                    before = handle.read()
                with open(work_path, "r", encoding="utf-8", errors="replace") as handle:
                    after = handle.read()
            except OSError:
                continue
            if before == after:
                continue
            diff = difflib.unified_diff(
                before.splitlines(), after.splitlines(), fromfile=rel, tofile=rel
            )
            patch_lines.append("\n".join(diff))
        if patch_lines:
            (task_dir / "final.patch").write_text(
                "\n".join(patch_lines), encoding="utf-8"
            )
    except Exception as error:  # noqa: BLE001
        outcome["workspace_error"] = str(error)
    return outcome


# ------------------------------------------------------------------ aggregating
def summarize_tasks(results: dict[str, dict[str, Any]], metas: dict[str, dict[str, Any]]) -> dict[str, Any]:
    valid = [r for r in results.values() if r.get("status") in {"pass", "fail"}]
    invalid = [r for r in results.values() if r.get("status") == "invalid"]
    attempted = len(valid)
    passed = sum(1 for r in valid if r["status"] == "pass")

    def kind_rate(kind: str) -> dict[str, Any]:
        subset = [
            r
            for r in valid
            if (metas.get(r.get("task_id", ""), {}).get("branch_kind")) == kind
            or r.get("branch_kind") == kind
        ]
        if not subset:
            return {"attempted": 0, "passed": 0, "rate": None}
        return {
            "attempted": len(subset),
            "passed": sum(1 for r in subset if r["status"] == "pass"),
            "rate": sum(1 for r in subset if r["status"] == "pass") / len(subset),
        }

    by_family: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for r in valid:
        family = r.get("task_family") or metas.get(r.get("task_id", ""), {}).get("task_family") or "unknown"
        by_family[family].append(r)
    family_rates = {
        family: sum(1 for r in items if r["status"] == "pass") / len(items)
        for family, items in by_family.items()
    }
    tokens = [r.get("usage", {}).get("total_tokens", 0) for r in valid]
    durations = [r.get("agent_wall_time_sec") for r in valid if r.get("agent_wall_time_sec") is not None]
    invalid_reasons = Counter(r.get("invalid_reason", "").split(":")[0] for r in invalid)
    return {
        "attempted": attempted,
        "passed": passed,
        "pass_rate": passed / attempted if attempted else None,
        "natural": kind_rate("natural"),
        "hidden": kind_rate("hidden"),
        "builder": kind_rate("builder"),
        "invalid": len(invalid),
        "invalid_reasons": dict(invalid_reasons),
        "families_attempted": len(by_family),
        "family_macro_pass_rate": (
            sum(family_rates.values()) / len(family_rates) if family_rates else None
        ),
        "family_rates": {k: round(v, 4) for k, v in sorted(family_rates.items())},
        "token_usage": {
            "mean_total": round(sum(tokens) / len(tokens)) if tokens else None,
            "median_total": sorted(tokens)[len(tokens) // 2] if tokens else None,
            "sum_total": sum(tokens),
        },
        "agent_wall_sec": {
            "mean": round(sum(durations) / len(durations), 1) if durations else None,
        },
    }


def write_report(
    run: dict[str, Any],
    results: dict[str, dict[str, Any]],
    metas: dict[str, dict[str, Any]],
) -> Path:
    summary = summarize_tasks(results, metas)
    lines: list[str] = []
    add = lines.append
    add(f"# the v1 release run report — {run['model']}")
    add("")
    add(f"- run_id: `{run['run_id']}`")
    add(f"- scope: `{run['scope']}` ({len(results)} task packages)")
    add(f"- model: `{run['model']}` endpoint: `{run['endpoint']}`")
    add(f"- cluster: `{run['cluster']}`")
    add(f"- started: {run['started']}  finished: {time.strftime('%Y-%m-%dT%H:%M:%S')}")
    add("")
    add("## Primary result (fresh-maintainer joint pass)")
    add("")
    add("| metric | value |")
    add("|---|---|")
    add(f"| attempted | {summary['attempted']} |")
    add(f"| passed (joint future+regression) | {summary['passed']} |")
    add(
        "| pass rate | "
        + (f"{summary['pass_rate']:.4f}" if summary["pass_rate"] is not None else "n/a")
        + " |"
    )
    add(
        "| natural pass rate | "
        + (f"{summary['natural']['rate']:.4f}" if summary["natural"]["rate"] is not None else "n/a")
        + f" ({summary['natural']['passed']}/{summary['natural']['attempted']}) |"
    )
    add(
        "| hidden pass rate | "
        + (f"{summary['hidden']['rate']:.4f}" if summary["hidden"]["rate"] is not None else "n/a")
        + f" ({summary['hidden']['passed']}/{summary['hidden']['attempted']}) |"
    )
    add(
        "| family-macro pass rate | "
        + (
            f"{summary['family_macro_pass_rate']:.4f}"
            if summary["family_macro_pass_rate"] is not None
            else "n/a"
        )
        + f" over {summary['families_attempted']} families |"
    )
    add(f"| invalid (excluded) | {summary['invalid']} |")
    if summary["invalid_reasons"]:
        add("")
        add("Invalid-cell reasons: " + ", ".join(f"{k}={v}" for k, v in summary["invalid_reasons"].items()))
    add("")
    add("## Token effort (agent calls only)")
    add("")
    add("| metric | value |")
    add("|---|---|")
    add(
        "| mean total tokens / attempted | "
        + (f"{summary['token_usage']['mean_total']}" if summary["token_usage"]["mean_total"] is not None else "n/a")
        + " |"
    )
    add(
        "| median total tokens / attempted | "
        + (f"{summary['token_usage']['median_total']}" if summary["token_usage"]["median_total"] is not None else "n/a")
        + " |"
    )
    add(
        "| mean agent wall time / attempted | "
        + (f"{summary['agent_wall_sec']['mean']}s" if summary["agent_wall_sec"]["mean"] is not None else "n/a")
        + " |"
    )
    add("")
    add("## Per-family detail")
    add("")
    add("| family | attempted | passed | rate |")
    add("|---|---|---|---|")
    family_rows: dict[str, dict[str, Any]] = defaultdict(lambda: {"attempted": 0, "passed": 0})
    for r in results.values():
        if r.get("status") not in {"pass", "fail"}:
            continue
        family = r.get("task_family") or "unknown"
        family_rows[family]["attempted"] += 1
        family_rows[family]["passed"] += 1 if r["status"] == "pass" else 0
    for family in sorted(family_rows):
        row = family_rows[family]
        add(f"| {family} | {row['attempted']} | {row['passed']} | {row['passed']/row['attempted']:.3f} |")
    add("")
    add("## Per-task results")
    add("")
    add("| task | kind | family | reward | future | regression | tokens | status |")
    add("|---|---|---|---|---|---|---|---|")
    for task_id in sorted(results):
        r = results[task_id]
        meta = metas.get(task_id, {})
        if r.get("status") == "invalid":
            add(
                f"| {task_id} | {meta.get('branch_kind', '')} | {r.get('task_family') or meta.get('task_family', '')} "
                f"| - | - | - | - | invalid: {str(r.get('invalid_reason'))[:60]} |"
            )
            continue
        verifier = r.get("verifier", {})
        add(
            f"| {task_id} | {meta.get('branch_kind', '')} | {r.get('task_family') or meta.get('task_family', '')} "
            f"| {verifier.get('joint_reward')} | {verifier.get('future_reward')} | "
            f"{verifier.get('regression_reward')} | {r.get('usage', {}).get('total_tokens', '')} "
            f"| {r['status']} |"
        )
    report = Path(run["output_root"]) / "REPORT.md"
    report.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return report


# ------------------------------------------------------------------- orchestrate
async def run_schedule(
    tasks: list[dict[str, Any]],
    run: dict[str, Any],
    client: TCloudClient,
    args: argparse.Namespace,
) -> dict[str, dict[str, Any]]:
    semaphore = asyncio.Semaphore(args.concurrency)
    results: dict[str, dict[str, Any]] = {}
    # Preload finished cells when resuming a previous run directory.  Only
    # pass/fail cells are kept; invalid cells are retried on resume.
    if args.resume:
        for task_dir in (Path(run["output_root"]) / "tasks").glob("*/result.json"):
            payload = json.loads(task_dir.read_text(encoding="utf-8"))
            if payload.get("status") in {"pass", "fail"}:
                results[task_dir.parent.name] = payload
        if results:
            print(f"resume: {len(results)} completed cells found, skipping them")
    progress = run["progress_log"]
    progress_handle = progress.open("a", encoding="utf-8")
    aggregate_handle = (Path(run["output_root"]) / "aggregate.jsonl").open("a", encoding="utf-8")

    counts = Counter()
    bar = None
    if args.progress and tqdm is not None:
        bar = tqdm(
            total=len(tasks),
            desc=f"the v1 release {args.scope} [{run['model']}]",
            unit="task",
            ncols=120,
        )

    def record(task_id: str, outcome: dict[str, Any]) -> None:
        counts[outcome.get("status", "unknown")] += 1
        line = json.dumps(
            {
                "task_id": task_id,
                "ts": time.time(),
                "status": outcome.get("status"),
                "reward": (outcome.get("verifier") or {}).get("joint_reward"),
                "invalid_reason": outcome.get("invalid_reason"),
                "total_tokens": (outcome.get("usage") or {}).get("total_tokens"),
            },
            sort_keys=True,
        )
        progress_handle.write(f"{line}\n")
        progress_handle.flush()
        aggregate_handle.write(f"{line}\n")
        aggregate_handle.flush()
        if bar is not None:
            bar.set_postfix(
                pass_=counts["pass"], fail=counts["fail"], invalid=counts["invalid"]
            )
            bar.update(1)

    async def worker(task: dict[str, Any]) -> None:
        task_id = task["task_id"]
        cfg = task["cfg"]
        if task_id in results:
            return
        image = task.get("image")
        if image is None:
            outcome = {
                "task_id": task_id,
                "status": "invalid",
                "invalid_reason": "no runtime image binding",
                "branch_kind": cfg.get("branch_kind"),
                "task_family": cfg.get("task_family"),
            }
            results[task_id] = outcome
            record(task_id, outcome)
            return
        async with semaphore:
            outcome = await run_one_task(cfg, image, run, client, args, lambda msg: None)
            outcome["task_id"] = task_id
            outcome["branch_kind"] = cfg.get("branch_kind")
            outcome["task_family"] = cfg.get("task_family")
            results[task_id] = outcome
            record(task_id, outcome)
            write_task_result(Path(run["output_root"]) / "tasks" / task_id, outcome)

    try:
        await asyncio.gather(*(worker(task) for task in tasks))
    finally:
        if bar is not None:
            bar.close()
        progress_handle.close()
        aggregate_handle.close()
    return results


def write_task_result(task_dir: Path, outcome: dict[str, Any]) -> None:
    task_dir.mkdir(parents=True, exist_ok=True)
    (task_dir / "result.json").write_text(
        json.dumps(outcome, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Run SpaghettiCodeBench v4 tasks against a chat model on TCloud sandboxes.",
        formatter_class=argparse.ArgumentDefaultsHelpFormatter,
    )
    parser.add_argument("--model", default="deepseek-v4-flash-0731", help="model id sent to the API")
    parser.add_argument(
        "--api-env",
        type=Path,
        default=DEFAULT_API_ENV,
        help="shell env file with MODEL_BASE_URL and API_KEY",
    )
    parser.add_argument(
        "--sandbox-env",
        type=Path,
        default=DEFAULT_SANDBOX_ENV,
        help="shell env file with TCLOUD_SANDBOX_* variables",
    )
    parser.add_argument("--endpoint", help="override chat completions base URL from api env")
    parser.add_argument(
        "--scope", choices=("maintenance", "builder", "all"), default="maintenance",
        help="which harbor package set to run",
    )
    parser.add_argument("--task-ids", help="comma-separated subset of task ids")
    parser.add_argument("--families", help="comma-separated subset of fork group / task family ids")
    parser.add_argument("--kind", choices=("natural", "hidden"), help="maintenance branch kind filter")
    parser.add_argument("--concurrency", type=int, default=6, help="parallel sandbox tasks")
    parser.add_argument("--sandbox-retries", type=int, default=2, help="infra retries after the first attempt")
    parser.add_argument("--sandbox-backoff-sec", type=int, default=30, help="exponential backoff base")
    parser.add_argument("--ready-timeout-sec", type=int, default=300)
    parser.add_argument("--agent-timeout-sec", type=int, default=1800, help="per-task agent budget")
    parser.add_argument("--max-agent-steps", type=int, default=60)
    parser.add_argument("--tool-timeout-sec", type=int, default=900, help="per shell command budget")
    parser.add_argument("--verifier-timeout-sec", type=int, default=3600)
    parser.add_argument("--max-output-tokens", type=int, default=DEFAULT_MAX_OUTPUT_TOKENS)
    parser.add_argument("--api-timeout-sec", type=int, default=300)
    parser.add_argument("--api-retry-delays-sec", nargs="*", type=int, default=[10, 30, 60])
    parser.add_argument("--ttl", type=int, default=10800, help="sandbox ttl seconds")
    parser.add_argument("--binding-file", type=Path, action="append", default=[])
    parser.add_argument("--binding-dir", type=Path, action="append", default=[])
    parser.add_argument("--output-root", type=Path, default=DEFAULT_OUTPUT_ROOT)
    parser.add_argument(
        "--run-dir",
        type=Path,
        help="reuse an existing run directory (results for pass/fail cells are kept; "
        "invalid cells are retried); implies --resume",
    )
    parser.add_argument("--tag", help="short tag appended to the run directory name")
    parser.add_argument("--resume", action="store_true", help="skip tasks with an existing result.json")
    parser.add_argument("--report-only", type=Path, help="regenerate REPORT.md from an output root and exit")
    parser.add_argument("--progress", action="store_true", default=True, help="show tqdm progress bar")
    parser.add_argument("--no-progress", dest="progress", action="store_false")
    parser.add_argument("--no-verify-binding", action="store_true", help="allow running without an image binding")
    args = parser.parse_args()

    if args.report_only is not None:
        return report_only(args.report_only)

    scopes = ["maintenance", "builder"] if args.scope == "all" else [args.scope]
    task_ids_filter = {item for item in (args.task_ids or "").split(",") if item}
    family_filter = {item for item in (args.families or "").split(",") if item}

    if not args.api_env.is_file():
        raise SystemExit(f"api env file not found: {args.api_env}")
    if not args.sandbox_env.is_file():
        raise SystemExit(f"sandbox env file not found: {args.sandbox_env}")
    api_env = parse_env_file(args.api_env)
    sandbox_env = parse_env_file(args.sandbox_env)

    endpoint = (
        args.endpoint
        or api_env.get("MODEL_BASE_URL")
        or api_env.get("OPENAI_BASE_URL")
    )
    api_key = api_env.get("API_KEY") or api_env.get("OPENAI_API_KEY")
    token = sandbox_env.get("TCLOUD_SANDBOX_TOKEN")
    base_url = sandbox_env.get("TCLOUD_SANDBOX_BASE_URL")
    cluster = sandbox_env.get("TCLOUD_SANDBOX_CLUSTER", "arsenal-hk-acs")
    owner = (
        sandbox_env.get("TCLOUD_SANDBOX_OWNER_LIST", "").split(",")[0].strip()
        # sandbox owner must come from TCLOUD_SANDBOX_OWNER_LIST
    )
    if not endpoint or not api_key:
        raise SystemExit("api env must export MODEL_BASE_URL and API_KEY")
    if not token or not base_url:
        raise SystemExit("sandbox env must export TCLOUD_SANDBOX_TOKEN and TCLOUD_SANDBOX_BASE_URL")

    binding = load_binding(args.binding_file, args.binding_dir)
    if not binding:
        print("warning: no image binding loaded; every task without a runtime image will be invalid")

    tasks: list[dict[str, Any]] = []
    for scope in scopes:
        for package in discover_tasks(scope):
            task_id = package.name
            if task_ids_filter and task_id not in task_ids_filter:
                continue
            try:
                cfg = task_config(package)
            except TCloudError as error:
                print(f"skip broken package {task_id}: {error}")
                continue
            if args.kind and cfg.get("branch_kind") != args.kind and scope == "maintenance":
                continue
            if not match_family_filter(family_filter, cfg):
                continue
            if task_ids_filter and task_id not in task_ids_filter:
                continue
            tasks.append(
                {
                    "task_id": task_id,
                    "scope": scope,
                    "cfg": cfg,
                    "image": binding.get(task_id),
                }
            )
    tasks.sort(key=lambda item: item["task_id"])
    if not tasks:
        raise SystemExit("no tasks selected")
    print(f"selected {len(tasks)} tasks ({sum(1 for t in tasks if t['image'])} with image binding)")

    output_root = args.output_root
    if not output_root.is_absolute():
        output_root = Path.cwd() / output_root
    tag = (args.tag or args.model.replace("/", "-")) + (f"-{args.scope}" if args.scope != "maintenance" else "")
    if args.run_dir is not None:
        if not args.run_dir.is_dir():
            raise SystemExit(f"--run-dir does not exist: {args.run_dir}")
        run_root = args.run_dir
        args.resume = True
        (run_root / "tasks").mkdir(parents=True, exist_ok=True)
        run_id = run_root.name
    else:
        run_id = f"{time.strftime('%Y%m%dT%H%M%S')}-{tag}"
        run_root = output_root / run_id
        run_root.mkdir(parents=True, exist_ok=True)
        (run_root / "tasks").mkdir(parents=True, exist_ok=True)
    run: dict[str, Any] = {
        "run_id": run_id,
        "output_root": run_root,
        "model": args.model,
        "endpoint": endpoint,
        "api_key": api_key,
        "cluster": cluster,
        "owner": owner,
        "scope": ",".join(scopes),
        "concurrency": args.concurrency,
        "sandbox_retries": args.sandbox_retries,
        "started": time.strftime("%Y-%m-%dT%H:%M:%S"),
        "task_dir": run_root / "tasks",
        "progress_log": run_root / "progress.log",
        "task_count": len(tasks),
    }
    safe_config = {
        "run_id": run_id,
        "model": args.model,
        "endpoint": endpoint,
        "api_key_sha256": hashlib.sha256(api_key.encode("utf-8")).hexdigest(),
        "cluster": cluster,
        "owner": owner,
        "scope": run["scope"],
        "concurrency": args.concurrency,
        "sandbox_retries": args.sandbox_retries,
        "sandbox_backoff_sec": args.sandbox_backoff_sec,
        "agent_timeout_sec": args.agent_timeout_sec,
        "max_agent_steps": args.max_agent_steps,
        "max_output_tokens": args.max_output_tokens,
        "api_timeout_sec": args.api_timeout_sec,
        "api_retry_delays_sec": args.api_retry_delays_sec,
        "tool_timeout_sec": args.tool_timeout_sec,
        "verifier_timeout_sec": args.verifier_timeout_sec,
        "ttl": args.ttl,
        "started": run["started"],
        "task_count": len(tasks),
    }
    (run_root / "config.json").write_text(
        json.dumps(safe_config, indent=2, sort_keys=True, default=str) + "\n",
        encoding="utf-8",
    )
    if binding:
        (run_root / "binding.json").write_text(
            json.dumps(binding, indent=2, sort_keys=True) + "\n", encoding="utf-8"
        )

    metas = {task["task_id"]: task["cfg"] for task in tasks}
    client_timeout = max(
        args.ttl, args.agent_timeout_sec + args.verifier_timeout_sec + 2400
    ) + 300

    async def orchestrate() -> None:
        client = TCloudClient(
            base_url,
            token,
            cluster,
            [owner],
            timeout_seconds=float(client_timeout),
            connection_limit=max(40, args.concurrency * 4),
        )
        async with client:
            await run_schedule(tasks, run, client, args)

    asyncio.run(orchestrate())

    # Reload finished results from the tasks directory (supports --resume runs).
    results: dict[str, dict[str, Any]] = {}
    for task_dir in (run_root / "tasks").glob("*/result.json"):
        results[task_dir.parent.name] = json.loads(task_dir.read_text(encoding="utf-8"))
    if not results:
        results = {}
    report_path = write_report(run, results, metas)
    (run_root / "summary.json").write_text(
        json.dumps(summarize_tasks(results, metas), indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    write_protocol(run_root, args, results, metas, finished=time.strftime("%Y-%m-%dT%H:%M:%S"))
    print(f"run root: {run_root}")
    print(f"report:   {report_path}")
    return 0


def write_protocol(
    run_root: Path,
    args: argparse.Namespace,
    results: dict[str, dict[str, Any]],
    metas: dict[str, dict[str, Any]],
    finished: str,
) -> Path:
    """Write the declared run protocol (fixed controls, per EVALUATION.md).

    SpaghettiCodeBench requires the task/seed set, maintainer panel, harness
    policy, and budget to be declared.  This artifact freezes the model
    identity, the exact harness, every budget knob (including the model
    output-token cap used for the run), the sandbox/retry policy, and the
    verifier contract together with the executed results.
    """
    manifest = RELEASE / "manifest.json"
    config = {}
    config_file = run_root / "config.json"
    if config_file.is_file():
        config = json.loads(config_file.read_text(encoding="utf-8"))
    task_ids = sorted(r.get("task_id", task_id) for task_id, r in results.items()) or sorted(metas)
    protocol = {
        "schema_version": PROTOCOL_SCHEMA,
        "run_id": run_root.name,
        "dataset": {
            "release_root": str(RELEASE),
            "release_manifest": "manifest.json",
            "release_manifest_sha256": (
                sha256_file(manifest) if manifest.is_file() else None
            ),
            "scope": config.get("scope") or args.scope,
            "task_count": len(results),
            "task_ids": task_ids,
            "selection": {
                "natural": sum(1 for m in metas.values() if m.get("branch_kind") == "natural"),
                "hidden": sum(1 for m in metas.values() if m.get("branch_kind") == "hidden"),
            },
        },
        "harness": {
            "name": HARNESS_NAME,
            "role": "fresh-context repository maintainer (single model per cell)",
            "description": (
                "Control-plane OpenAI-compatible chat-completions agent loop with a single "
                "run_shell tool executed inside the TCloud sandbox (cwd=/app); verifier assets "
                "are uploaded only after the agent phase.  Same pattern as the internal "
                "muses_chat_tools harness (scripts/muses_tool_agent.py); self-contained copy "
                "in runner/tool_agent.py."
            ),
        },
        "model": {
            "id": config.get("model") or args.model,
            "provider_route": config.get("endpoint") or args.endpoint or "api-env MODEL_BASE_URL",
        },
        "budget": {
            "max_output_tokens": config.get("max_output_tokens", args.max_output_tokens),
            "max_agent_steps": config.get("max_agent_steps", args.max_agent_steps),
            "agent_timeout_sec": config.get("agent_timeout_sec", args.agent_timeout_sec),
            "tool_timeout_sec": config.get("tool_timeout_sec", args.tool_timeout_sec),
            "api_timeout_sec": config.get("api_timeout_sec", args.api_timeout_sec),
            "api_retry_delays_sec": config.get("api_retry_delays_sec", args.api_retry_delays_sec),
        },
        "sandbox": {
            "cluster": config.get("cluster") or args.sandbox_env.name,
            "concurrency": config.get("concurrency", args.concurrency),
            "sandbox_retries": config.get("sandbox_retries", args.sandbox_retries),
            "sandbox_backoff_sec": config.get("sandbox_backoff_sec", args.sandbox_backoff_sec),
            "ready_timeout_sec": args.ready_timeout_sec,
            "ttl_sec": config.get("ttl", args.ttl),
            "image_source": "digest-pinned VPC runtime binding (task_id -> image URI)",
        },
        "verifier": {
            "script": "tests/test.sh of the released task package (public evaluator)",
            "joint_rule": "future_reward == 1 and regression_reward == 1 and exit code 0",
            "timeout_sec": config.get("verifier_timeout_sec", args.verifier_timeout_sec),
        },
        "invalid_cell_policy": (
            "cells without a verifier result (no image binding, sandbox infra failure "
            "after retries, persistent model-provider failure) are excluded from rates "
            "and rerun; they are never scored as pass or fail"
        ),
        "timeline": {
            "started": config.get("started") or run_root.name[:15],
            "finished": finished,
            "completed_cells": len(results),
        },
    }
    path = run_root / "protocol.json"
    path.write_text(json.dumps(protocol, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return path


def report_only(root: Path) -> int:
    task_root = root / "tasks"
    results = {}
    metas = {}
    for task_dir in sorted(task_root.glob("*")):
        result_file = task_dir / "result.json"
        if not result_file.is_file():
            continue
        result = json.loads(result_file.read_text(encoding="utf-8"))
        results[task_dir.name] = result
        metas[task_dir.name] = {
            "branch_kind": result.get("branch_kind"),
            "task_family": result.get("task_family"),
        }
    if not results:
        print("no result.json files found under", root)
        return 1
    run = {
        "run_id": root.name,
        "output_root": root,
        "model": "?",
        "endpoint": "?",
        "cluster": "?",
        "scope": "?",
        "started": "?",
    }
    config_file = root / "config.json"
    if config_file.is_file():
        config = json.loads(config_file.read_text(encoding="utf-8"))
        run.update(
            {
                "run_id": config.get("run_id", root.name),
                "model": config.get("model", "?"),
                "endpoint": config.get("endpoint", "?"),
                "cluster": config.get("cluster", "?"),
                "scope": config.get("scope", "?"),
                "started": config.get("started", "?"),
            }
        )
    report = write_report(run, results, metas)
    fallback_args = argparse.Namespace(
        scope="maintenance",
        max_output_tokens=DEFAULT_MAX_OUTPUT_TOKENS,
        max_agent_steps=60,
        agent_timeout_sec=1800,
        tool_timeout_sec=900,
        api_timeout_sec=300,
        api_retry_delays_sec=[10, 30, 60],
        concurrency=6,
        sandbox_retries=2,
        sandbox_backoff_sec=30,
        ready_timeout_sec=300,
        ttl=10800,
        verifier_timeout_sec=3600,
        tag=None,
    )
    write_protocol(root, fallback_args, results, metas, finished=time.strftime("%Y-%m-%dT%H:%M:%S"))
    print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
