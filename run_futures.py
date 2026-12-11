#!/usr/bin/env python3
"""Run the v7 sibling futures with the same DeepSeek/GLM trajectories.

Each unit is one family/future/model: start from that family's canonical41 app,
show only the future instruction, snapshot the model workspace, then run the
future's public test in an artifact-only verifier cell.
"""
from __future__ import annotations

import argparse
import asyncio
from concurrent.futures import ThreadPoolExecutor
from contextvars import ContextVar
import hashlib
import json
import re
from pathlib import Path
import shutil
import sys
import tempfile
import time
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
ENGINE_ROOT = ROOT / "runner"
if not ENGINE_ROOT.is_dir():
    ENGINE_ROOT = ROOT.parent / "SpaghettiCodeBench-v4" / "runner"
sys.path.insert(0, str(ENGINE_ROOT))
import full_protocol as engine  # noqa: E402

sys.path.insert(0, str(ROOT))
import run_builders as rb  # noqa: E402
from suite.run_suite import IGNORE as REFERENCE_IGNORE

MAINTAINER_PANEL = ("tokenhub/deepseek-v4.1-flash-1017", "zhipu/glm-5.3-flash")
MODELS = MAINTAINER_PANEL
# Maintainers that may be asked to implement a future; builders are every model
# whose saved 41-round trajectory exists.
MAINTAINERS = MAINTAINER_PANEL
BUILDERS = rb.ALL_MODELS
FUTURES = tuple(range(1, 6))
REFERENCE = "ref41"
DEFAULT_AGENT_STEPS = 80
# Shipped builder packs, one per model; a complete (41-round) trajectory wins.
BUILDER_RUNS = tuple(ROOT / "runs" / name for name in (
    "deepseek-v4-flash-0731", "glm-5.3-flash", "gpt-6.2-sol",
) if (ROOT / "runs" / name).is_dir())


def repair_runs(root: Path = ROOT) -> list[Path]:
    """Post-41 repair runs (run_builders.py --stage repair) that finished."""
    return sorted(path.parent for path in (Path(root) / "runs").glob("v7-builder-repair-*/repair-summary.json"))


def read(path):
    return json.loads(Path(path).read_text(encoding="utf-8"))


def sha_file(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def tree_digest(path: Path) -> str:
    h = hashlib.sha256()
    for item in sorted(path.rglob("*")):
        if item.is_file() and "__pycache__" not in item.parts and item.suffix not in {".pyc", ".pyo"}:
            h.update(item.relative_to(path).as_posix().encode()); h.update(b"\0")
            h.update(item.read_bytes()); h.update(b"\0")
    return h.hexdigest()


def repair_state(family, builder_model, root: Path = ROOT, pack: Path | None = None):
    """(current_judge, repair_state) for this base.

    Model packs store repairs under ``<pack>/repair/<task-id>``; standalone
    builder runs keep the historical ``runs/v7-builder-repair-*`` layout.
    """
    if pack is not None:
        base = Path(pack) / "repair" / family["id"]
        rejudge, record = base / "rejudge.json", base / "repair" / "record.json"
        if not record.is_file():
            return None, None
        current = (read(rejudge).get("judge") or {}).get("status") if rejudge.is_file() else None
        return current, read(record)
    for run in reversed(repair_runs(root)):
        base = run / "builder" / quote(builder_model, safe="") / family["id"]
        if not (base / "rejudge.json").is_file():
            continue
        current = (read(base / "rejudge.json").get("judge") or {}).get("status")
        record = base / "repair" / "record.json"
        return current, (read(record) if record.is_file() else None)
    return None, None


def builder_record(family, builder_model, runs=BUILDER_RUNS):
    """Resolve a builder's base repository; None when it has no complete trajectory."""
    record = None
    root = ROOT
    pack = None
    for run in runs:
        run = Path(run)
        path = run / "builder" / quote(builder_model, safe="") / family["id"] / "record.json"
        if path.is_file():
            candidate = read(path)
            if len(candidate.get("rounds", [])) == 41:
                record = candidate
                if (run / "model.json").is_file():
                    pack = run
                    root = ROOT
                else:
                    root = run.parent.parent
                break
    if record is None:
        return None
    final = record["rounds"][-1]
    if final.get("round") != 41:
        raise ValueError(f"builder trajectory is not ordered: {family['family']}/{builder_model}")
    archive = (Path(root) / final["artifact"]).resolve()
    if not archive.is_file() and pack is not None:
        archive = (Path(pack) / final["artifact"]).resolve()
    if not archive.is_file():
        raise ValueError(f"missing builder artifact: {family['family']}/{builder_model}")
    digest = sha_file(archive)
    if digest != final.get("artifact_sha256") or digest != final.get("snapshot_sha256"):
        raise ValueError(f"builder artifact identity mismatch: {family['family']}/{builder_model}")
    recorded = (record.get("judge") or {}).get("status")
    current, repair = repair_state(family, builder_model, root, pack)
    if repair is None and isinstance(record.get("repair"), dict):
        embedded = record["repair"]
        if embedded.get("artifact") and embedded.get("artifact_sha256"):
            repair = {
                "status": embedded.get("status"),
                "source_artifact_sha256": embedded.get("source_artifact_sha256", digest),
                "artifact": embedded["artifact"],
                "artifact_sha256": embedded["artifact_sha256"],
                "judge": embedded.get("judge"),
            }
    base = {
        "builder_model": builder_model,
        "builder_base": "r41",
        "builder_source": str(archive),
        "builder_artifact_sha256": digest,
        "builder_final_judge": recorded,
        "builder_current_judge": current or recorded,
        "builder_repair_judge": None,
    }
    if repair is not None and repair.get("status") == "complete":
        if repair.get("source_artifact_sha256") != digest:
            raise ValueError(f"repair source differs from builder R41: {family['family']}/{builder_model}")
        repaired = (Path(root) / repair["artifact"]).resolve()
        if not repaired.is_file() and pack is not None:
            repaired = (Path(pack) / repair["artifact"]).resolve()
        if not repaired.is_file() or sha_file(repaired) != repair.get("artifact_sha256"):
            raise ValueError(f"repair artifact identity mismatch: {family['family']}/{builder_model}")
        base.update({"builder_base": "repair", "builder_source": str(repaired),
                     "builder_artifact_sha256": repair["artifact_sha256"],
                     "builder_repair_judge": (repair.get("judge") or {}).get("status")})
    return base


def future_fingerprint(instruction_sha: str, tests: Path) -> str:
    """Identity of what a maintainer was asked and graded by (instruction + test tree)."""
    return hashlib.sha256((instruction_sha + tree_digest(tests)).encode()).hexdigest()


def measured_fingerprints(prior_runs) -> set[tuple[str, int, str]]:
    """(family, future, fingerprint) already measured by saved runs."""
    seen = set()
    for run in prior_runs:
        run = Path(run)
        run = run if run.is_absolute() else ROOT / run
        protocol_path = run / "future-protocol.json"
        if not protocol_path.is_file():
            continue
        for task in read(protocol_path)["tasks"]:
            staged = run / "helpers/future-tests" / task["family"] / f"future-{task['future']}"
            if staged.is_dir():
                seen.add((task["family"], task["future"],
                          future_fingerprint(task["instruction_sha256"], staged)))
    return seen


def tasks_for(families=None, futures=None, models=None, builders=None, include_failed_bases=False,
              stale_vs=None, reference_archives=None, builder_runs=None, *,
              frozen_bases=None, reference_only=False):
    runs = tuple(builder_runs) if builder_runs else BUILDER_RUNS
    registry = read(ROOT / "tasks.json")["families"]
    wanted_families = set(families or [f["family"] for f in registry])
    wanted_futures = set(futures or FUTURES)
    maintainers = tuple(models) if models else MAINTAINERS
    wanted_maintainers = set(maintainers)
    pack_models = {read(run / "model.json")["model"] for run in (builder_runs or ())
                   if (Path(run) / "model.json").is_file()}
    builder_models = (tuple(builders) if builders
                      else tuple(sorted(pack_models)) if pack_models else BUILDERS)
    wanted_builders = set(builder_models)
    measured = measured_fingerprints(stale_vs) if stale_vs else None
    rows = []
    for family in registry:
        name = family["family"]
        if name not in wanted_families:
            continue
        bases = []
        if frozen_bases is not None:
            bases.append(frozen_bases[name])
        elif not reference_only:
            for builder_model in builder_models:
                if builder_model not in wanted_builders:
                    continue
                base = builder_record(family, builder_model, runs)
                if base is not None:
                    effective = base["builder_repair_judge"] or base["builder_current_judge"]
                    if effective == "pass" or include_failed_bases:
                        bases.append(base)
        if reference_archives is not None and (bases or reference_only):
            target = reference_archives / f"{name}.tar.gz"
            if not reference_only or not target.is_file():
                source = ROOT / "private/references" / family["id"] / "round-41/app"
                with tempfile.TemporaryDirectory() as tmp:
                    clean = Path(tmp) / "app"
                    shutil.copytree(source, clean, ignore=REFERENCE_IGNORE, symlinks=True)
                    archive = engine.base.archive_tree(clean)
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.move(archive, target)
            bases.append({
                "builder_model": REFERENCE, "builder_base": REFERENCE,
                "builder_source": str(target.relative_to(ROOT)),
                "builder_artifact_sha256": sha_file(target),
                "builder_final_judge": None, "builder_current_judge": None,
                "builder_repair_judge": None,
            })
        manifest_path = ROOT / "private/futures" / name / "manifest.json"
        if not manifest_path.is_file():
            raise ValueError(f"missing future manifest: {name}")
        manifest = read(manifest_path)
        for future in manifest["futures"]:
            number = int(future["future"])
            if number not in wanted_futures:
                continue
            package = ROOT / "harbor/builder_tasks" / family["id"] / "futures" / f"future-{number}"
            instruction = package / "instruction.md"
            tests = package / "tests"
            runner = tests / "run.sh"
            if measured is not None and (name, number, future_fingerprint(sha_file(instruction), tests)) in measured:
                continue
            if not instruction.is_file() or not runner.is_file():
                raise ValueError(f"missing future public artifact: {name}/future-{number}")
            instruction_sha = sha_file(instruction)
            tests_sha = tree_digest(tests)
            for base in bases:
                for model in maintainers:
                    if model not in wanted_maintainers:
                        continue
                    rows.append({
                        "family": name, "task_id": family["id"], "future": number,
                        "builder_model": base["builder_model"], "model": model,
                        "builder_final_judge": base["builder_final_judge"],
                        "builder_current_judge": base["builder_current_judge"],
                        "builder_base": base["builder_base"],
                        "builder_repair_judge": base["builder_repair_judge"],
                        "builder_source": base["builder_source"],
                        "builder_artifact_sha256": base["builder_artifact_sha256"],
                        "instruction": str(instruction.relative_to(ROOT)),
                        "test_dir": str(tests.relative_to(ROOT)), "test_runner": str(runner.relative_to(ROOT)),
                        "instruction_sha256": instruction_sha, "test_sha256": sha_file(runner),
                        "test_tree_sha256": tests_sha,
                        "test_kind": family["test_kind"],
                    })
                    if base.get("imputed") == "failed_base_zero":
                        rows[-1]["builder_zero"] = base["imputed"]
    if not rows:
        raise ValueError("no future tasks selected")
    return rows


def share_reference(tasks, run_dir, reference_run: Path):
    """Populate ref41 cells from one finished reference-control run."""
    for task in tasks:
        if task["builder_base"] != REFERENCE:
            continue
        relative = (Path("futures") / "ref41" / quote(task["model"], safe="")
                    / task["family"] / f"future-{task['future']}")
        source = reference_run / relative / "record.json"
        if not source.is_file() or read(source).get("status") != "complete":
            raise ValueError(f"shared reference cell is missing or incomplete: {source}")
        destination = run_dir / relative
        if destination.exists():
            shutil.rmtree(destination)
        shutil.copytree(source.parent, destination)
        record = read(destination / "record.json")
        artifact = destination / "snapshots" / "final.tar.gz"
        if artifact.is_file():
            record["artifact"] = str(artifact.relative_to(ROOT))
        log = (record.get("test") or {}).get("log")
        if log:
            attempt = destination / "test" / Path(log).name
            if attempt.is_dir():
                record["test"]["log"] = str(attempt.relative_to(ROOT))
        save(destination / "record.json", record)
        task["reference_source"] = str(reference_run)
    return tasks


def protocol(tasks, run_dir, concurrency, max_agent_steps=DEFAULT_AGENT_STEPS, reference_run=None):
    builder_models = sorted({x["builder_model"] for x in tasks})
    maintainer_models = sorted({x["model"] for x in tasks})
    # Only maintainers are called; builder trajectories are saved artifacts.
    models = maintainer_models
    return {
        "schema_version": "spaghetticodebench.v7.future_model_protocol.v2",
        "models": models, "builder_models": builder_models,
        "maintainer_models": maintainer_models, "tasks": tasks,
        "task_count": len(tasks),
        "expected_tasks": len(tasks),
        "max_agent_steps": max_agent_steps,
        "reference_mode": "shared" if reference_run else "per-run",
        "reference_run": str(reference_run) if reference_run else None,
        "concurrency": concurrency,
        "base": "saved R41, passing post-41 repair, or canonical reference41 control",
        "agent_prompt": "selected canonical41 workspace plus one future instruction; evaluator tests hidden",
        "verifier": "future tests staged in /v7-future-tests and run against the saved snapshot",
        "isolation": "one independent builder/future/maintainer workspace; sibling outputs never shared",
        "resampling": "valid test outcomes are never rerun; inconclusive cells retry from saved snapshots until a complete result or no recoverable snapshot remains",
        "run_dir": str(run_dir.relative_to(ROOT)),
        "model_calls_enabled": True,
    }


NATIVE_MAINTAINERS = ("tokenhub/deepseek-v4-flash-0731", "zhipu/glm-5.3-flash")
_FUTURE_TURN_CAP = ContextVar("future_turn_cap", default=None)
_builder_native_agent = engine.run_native_codex


async def _native_future_dispatch(**kwargs):
    cap = _FUTURE_TURN_CAP.get()
    if cap is None:
        return await _builder_native_agent(**kwargs)
    from codex_future_agent import run_native_future

    return await run_native_future(max_steps=cap, **kwargs)


def native_identity():
    import codex_future_agent

    return {
        "version": codex_future_agent.VERSION,
        "turn_accounting": codex_future_agent.TURN_ACCOUNTING,
        "transport_sha256": sha_file(Path(codex_future_agent.__file__)),
        "builder_runner_sha256": sha_file(Path(rb.__file__)),
        "registry_sha256": sha_file(ROOT / "tasks.json"),
        "binding_sha256": sha_file(rb.BINDING),
        "runner_sha256": sha_file(Path(__file__)),
        "engine_sha256": rb.digest(ENGINE_ROOT),
    }


def native_routes(run_dir, models):
    from urllib.parse import urlsplit, urlunsplit

    options = engine.build_parser().parse_args(rb.engine_args(run_dir, 1, tuple(models)))
    runtime, _ = engine._load_runtime_config(options)
    routes = {}
    for model, route in runtime["model_runtime"].items():
        endpoint = urlsplit(route["endpoint"])
        if endpoint.scheme not in {"http", "https"} or not endpoint.hostname or (
                endpoint.username or endpoint.password or endpoint.query or endpoint.fragment):
            raise ValueError(f"invalid native route for {model}")
        routes[model] = {
            "endpoint": urlunsplit((endpoint.scheme, endpoint.netloc, endpoint.path.rstrip("/"), "", "")),
            "api_env": route["api_env"],
            "wire_model": model,
        }
    return routes


def declare_native(run_dir, bases, cap, concurrency, reference_run=None, *,
                   families=None, futures=None):
    if not run_dir.is_relative_to(ROOT) or type(cap) is not int or cap < 1:
        raise ValueError("native declaration requires a release run directory and positive integer cap")
    if families is None:
        families = [row["family"] for row in read(ROOT / "tasks.json")["families"]]
    future_numbers = FUTURES if futures is None else futures
    if bases is not None and set(bases) != set(families):
        raise ValueError("frozen builder bases do not span the selected family panel")
    if bases is None and reference_run is not None:
        raise ValueError("a reference-only run cannot reuse a reference")
    if bases is not None:
        if len({base["builder_model"] for base in bases.values()}) != 1:
            raise ValueError("one native future declaration must have one Builder identity")
        for family, base in bases.items():
            verdict = base["builder_repair_judge"] or base["builder_current_judge"]
            if verdict != "pass" and base.get("imputed") != "failed_base_zero":
                raise ValueError(f"base has no eligible verdict: {family}")
    tasks = tasks_for(families, futures=future_numbers, models=NATIVE_MAINTAINERS,
                      frozen_bases=bases, reference_only=bases is None,
                      reference_archives=run_dir / "reference-bases" if bases is None else None)
    keys = {(t["family"], t["future"], t["model"]) for t in tasks}
    expected = {(family, future, model) for family in families for future in future_numbers
                for model in NATIVE_MAINTAINERS}
    if keys != expected or len(tasks) != len(expected):
        raise ValueError("native future declaration does not match its exact panel")
    doc = protocol(tasks, run_dir, concurrency, cap, reference_run)
    doc.update(framework="codex-native", native_codex=native_identity(),
               native_routes=native_routes(run_dir, doc["models"]), agent_timeout_sec=1800)
    if reference_run is not None:
        path = reference_run / "future-protocol.json"
        ref = read(path)
        if (ref.get("framework") != "codex-native" or ref.get("native_codex") != doc["native_codex"]
                or ref.get("native_routes") != doc["native_routes"]
                or ref.get("builder_models") != [REFERENCE] or ref.get("max_agent_steps") != 20):
            raise ValueError("native futures require a same-harness cap20 reference declaration")
        ref_tasks = {(t["family"], t["future"], t["model"]): t for t in ref["tasks"]}
        for t in tasks:
            match = ref_tasks.get((t["family"], t["future"], t["model"]))
            if match is None or any(t[k] != match[k] for k in
                                    ("instruction_sha256", "test_sha256", "test_tree_sha256")):
                raise ValueError(f"native reference task differs: {t['family']}/{t['future']}/{t['model']}")
        doc["reference_protocol_sha256"] = sha_file(path)
    path = run_dir / "future-protocol.json"
    if path.is_file():
        if read(path) != doc:
            raise ValueError(f"native future protocol differs from existing declaration: {path}")
    else:
        save(path, doc)
    return doc


def validate_native_agent(agent, cap):
    if (agent.get("framework") != "codex-native" or agent.get("turn_cap") != cap
            or type(agent.get("steps")) is not int or not 0 < agent["steps"] <= cap
            or agent.get("status") not in {"complete", "step_limit"}
            or (agent["status"] == "step_limit" and agent["steps"] != cap)):
        raise ValueError("missing or invalid native assistant-turn receipt")


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temp = path.with_suffix(path.suffix + ".tmp")
    temp.write_text(json.dumps(value, indent=2, ensure_ascii=False) + "\n")
    temp.replace(path)


def canonical_artifacts(run_dir, tasks, cache):
    for task in tasks:
        if task.get("builder_zero") == "failed_base_zero":
            continue
        key = (task["builder_model"], task["family"])
        if key in cache:
            continue
        source = (ROOT / task["builder_source"]).resolve()
        if not source.is_file() or sha_file(source) != task["builder_artifact_sha256"]:
            raise ValueError(f"builder base identity mismatch: {key}")
        target = run_dir / "helpers" / "builders" / quote(task["builder_model"], safe="") / f"{task['family']}.tar.gz"
        target.parent.mkdir(parents=True, exist_ok=True)
        if not target.is_file() or sha_file(target) != task["builder_artifact_sha256"]:
            shutil.copy2(source, target)
        cache[key] = target
    return cache


def make_test_suite(run_dir, task):
    suite = run_dir / "helpers" / "future-tests" / task["family"] / f"future-{task['future']}"
    if not suite.is_dir():
        suite.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(ROOT / task["test_dir"], suite)
    expected = task.get("test_tree_sha256")
    if expected is not None and tree_digest(suite) != expected:
        raise ValueError(f"future test tree differs from declaration: {task['family']}/{task['future']}")
    return suite


def prompt_text(task, max_agent_steps=DEFAULT_AGENT_STEPS):
    path = ROOT / task["instruction"]
    instruction = path.read_bytes()
    if hashlib.sha256(instruction).hexdigest() != task["instruction_sha256"]:
        raise ValueError(f"future instruction differs from declaration: {path}")
    budget = (f"You have at most {max_agent_steps} assistant turns, including tool-call turns. "
              "Make the changes in /app before reaching the limit.\n\n"
              if max_agent_steps != DEFAULT_AGENT_STEPS else "")
    return (
        engine.BUILDER_ROLE
        + "\nThis is a one-shot maintainer task on the completed canonical41 implementation already in /app. "
          "Implement exactly one future behavior described below. Preserve all existing canonical41 behavior. "
          "Do not modify or create tests; do not inspect evaluator-private material. Work only in /app.\n\n"
        + budget
        + f"Future {task['future']} requirement for {task['family']}:\n"
        + instruction.decode("utf-8")
    )


def test_command():
    return (
        "set +e; cd /app; "
        "if [ -x /opt/venv/bin/python ]; then export PYTHON=/opt/venv/bin/python; "
        "else unset PYTHON; fi; "
        "REPOHEALTH_APP_DIR=/app SPCB_APP=/app PYTHONPATH=/app "
        "PYTHONDONTWRITEBYTECODE=1 "
        "bash /v7-future-tests/run.sh 2>&1; rc=$?; "
        "printf 'TEST_EXIT=%s\\n' \"$rc\"; exit 0"
    )


def classify_future_test(exit_code, log):
    if exit_code is None:
        return "unknown", "missing TEST_EXIT marker"
    if exit_code == 0:
        return "pass", None
    setup_errors = (
        r"(?im)can't open file ['\"]/v7-future-tests/",
        r"(?im)No module named (?:pytest|_pytest)\b",
        r"(?im)^(?:bash: )?/v7-future-tests/[^\n]*: (?:No such file or directory|Permission denied|command not found)",
        r"(?im)SyntaxError:.*v7-future-tests",
    )
    if any(re.search(pattern, log) for pattern in setup_errors):
        return "unknown", "future verifier script, interpreter, or fixture setup error"
    return "fail", None


async def run_test(client, runtime, run, args, run_dir, task, output, artefact):
    suite = make_test_suite(run_dir, task)
    phases = [
        {"type": "upload_tree", "label": "future_tests", "local": suite,
         "remote_target": "/v7-future-tests", "as_archive_into": True},
        {"type": "exec", "label": "future_test", "check": False, "timeout": 900,
         "command": test_command()},
    ]
    quota, image = rb.quota_and_image(next(x for x in read(ROOT / "tasks.json")["families"]
                                           if x["family"] == task["family"]))
    log_dir = output / "test"
    result = {"exit": None, "status": "unknown", "error": "test not run", "log": None}
    for attempt in range(3):
        try:
            outcome = await engine.run_sandbox_cell(
                cfg={"task_id": "v7-future-cell", "description": f"v7 future {task['family']}/{task['future']} {task['model']}"},
                run=run, client=client, image=image,
                name_prefix="v7f-" + hashlib.sha256(
                    f"{run_dir.name}:{task['builder_model']}:{task['family']}:{task['future']}:{task['model']}:{attempt}".encode()).hexdigest()[:12],
                quota=quota, phases=phases, log_dir=log_dir,
                logger=lambda message: None, args=args, overlay_tar=artefact)
        except Exception as error:
            result["error"] = f"{type(error).__name__}: {error}"
            continue
        attempt_log = Path(outcome["log_dir"]) if outcome.get("log_dir") else None
        result["log"] = str(attempt_log) if attempt_log else None
        if not outcome.get("ok"):
            result["error"] = outcome.get("error") or "sandbox/verifier execution failed"
            continue
        code = rb.recorded_test_exit(attempt_log, "future_test")
        log = rb.test_log(attempt_log, "future_test")
        status, error = classify_future_test(code, log)
        result.update({"exit": code, "status": status, "error": error})
        if status != "unknown":
            return result
    return result


async def run_task(client, runtime, run, args, run_dir, task, canonical):
    output = (run_dir / "futures" / quote(task["builder_model"], safe="")
              / quote(task["model"], safe="") / task["family"] / f"future-{task['future']}")
    record_path = output / "record.json"
    native = getattr(args, "native_future", False)
    identity = ({"maintainer_framework": "codex-native",
                 "max_agent_steps": args.max_agent_steps,
                 "future_protocol_sha256": args.future_protocol_sha256}
                if native else {})
    if native:
        identity.update({k: task[k] for k in ("builder_artifact_sha256", "instruction_sha256",
                                              "test_sha256", "test_tree_sha256")})
    if record_path.is_file():
        record = read(record_path)
        if native and any(record.get(k) != v for k, v in identity.items()):
            raise ValueError(f"saved future cell uses a different native protocol: {record_path}")
        if record.get("status") == "complete":
            if native:
                if not rb.valid_test_result(record.get("test")) or (
                        record.get("imputed") != task.get("builder_zero")):
                    raise ValueError(f"invalid saved native future verdict: {record_path}")
                if not record.get("imputed"):
                    validate_native_agent(record["native_agent"], args.max_agent_steps)
            return record
    else:
        record = {"family": task["family"], "future": task["future"], "model": task["model"],
                  "builder_model": task["builder_model"],
                  "builder_source": task["builder_source"],
                  "builder_artifact_sha256": task["builder_artifact_sha256"],
                  "builder_final_judge": task["builder_final_judge"],
                  "builder_current_judge": task.get("builder_current_judge"),
                  "builder_base": task.get("builder_base", "r41"),
                  "builder_repair_judge": task.get("builder_repair_judge"),
                  "instruction_sha256": task["instruction_sha256"], "test_sha256": task["test_sha256"],
                  "status": "inconclusive", "attempts": [], "artifact": None, "test": None}
        record.update(identity)
    if task.get("builder_zero") == "failed_base_zero":
        record.update(status="complete", imputed="failed_base_zero",
                      test={"exit": 1, "status": "fail",
                            "error": "canonical41 still fails after three valid repair judgments",
                            "log": None})
        save(record_path, record)
        return record
    output.mkdir(parents=True, exist_ok=True)
    # A saved candidate plus test failure is a valid terminal outcome. On a
    # resumed infrastructure run, reuse the saved snapshot and retry only the
    # artifact test; never resample a completed model workspace.
    saved = record.get("artifact")
    if saved:
        if native:
            validate_native_agent(record["native_agent"], args.max_agent_steps)
        saved_path = (ROOT / saved).resolve()
        saved_hash = record.get("artifact_sha256")
        if (saved_path.is_file() and saved_path.is_relative_to(ROOT)
                and isinstance(saved_hash, str) and sha_file(saved_path) == saved_hash):
            test = await run_test(client, runtime, run, args, run_dir, task, output, saved_path)
            record["test"] = test
            if ((test["status"] == "pass" and test["exit"] == 0)
                    or (test["status"] == "fail" and test["exit"] not in (0, None))):
                record["status"] = "complete"
            else:
                record["status"] = "inconclusive"
            save(record_path, record)
            return record
    snapshots = output / "snapshots"
    snapshots.mkdir(parents=True, exist_ok=True)
    phases = [
        {"type": "prompt_agent", "label": "agent_01", "model": task["model"],
         "framework": "shell", "endpoint": runtime["model_runtime"][task["model"]]["endpoint"],
         "api_key": runtime["model_runtime"][task["model"]]["api_key"],
         "sdk": runtime["model_runtime"][task["model"]].get("sdk"),
         "prompt": prompt_text(task, args.max_agent_steps),
         "timeout_sec": getattr(args, "agent_timeout_sec", 1800)},
        {"type": "snapshot", "label": "snapshot_01"},
        {"type": "exec", "label": "snapshot_digest_01", "check": True, "timeout": 60,
         "command": "sha256sum /tmp/snapshot.tar.gz | tee /tmp/v7-snapshot.sha256"},
    ]
    if native:
        phases[0] = rb.agent_phase("agent_01", task["model"], runtime,
                                   phases[0]["prompt"], "codex-native",
                                   timeout_sec=args.agent_timeout_sec)
    quota, image = rb.quota_and_image(next(x for x in read(ROOT / "tasks.json")["families"]
                                           if x["family"] == task["family"]))
    recovered = rb.recover_snapshot(output / "agent", "01")
    # One model attempt per pass. Infrastructure retries are done by resuming
    # the same frozen run after TCloud capacity recovers; a failed sandbox must
    # not block every later family or multiply model calls.
    for attempt in range(1):
        if recovered["archive"] is not None:
            break
        try:
            outcome = await engine.run_sandbox_cell(
                cfg={"task_id": "v7-future-cell", "description": f"v7 future {task['family']}/{task['future']} {task['model']}"},
                run=run, client=client, image=image,
                name_prefix="v7f-" + hashlib.sha256(
                    f"{run_dir.name}:agent:{task['builder_model']}:{task['family']}:{task['future']}:{task['model']}:{attempt}".encode()).hexdigest()[:12],
                quota=quota, phases=phases, log_dir=output / "agent",
                logger=lambda message: None, args=args, overlay_tar=canonical)
            attempt_log = Path(outcome["log_dir"]) if outcome.get("log_dir") else None
            record["attempts"].append({"kind": "agent", "ok": outcome.get("ok", False),
                                       "error": outcome.get("error"), "log": str(attempt_log) if attempt_log else None})
            recovered = rb.recover_snapshot(output / "agent", "01")
            if recovered.get("archive") is not None:
                break
        except Exception as error:
            record["attempts"].append({"kind": "agent", "ok": False, "error": f"{type(error).__name__}: {error}"})
    if recovered.get("archive") is None:
        record.update({"status": "inconclusive", "error": recovered.get("error") or "no saved model output"})
        save(record_path, record)
        return record
    artifact = snapshots / "final.tar.gz"
    shutil.copy2(recovered["archive"], artifact)
    digest = sha_file(artifact)
    if digest != recovered.get("sha256"):
        record.update({"status": "inconclusive", "error": "snapshot digest mismatch"})
        save(record_path, record)
        return record
    record["artifact"] = str(artifact.relative_to(ROOT))
    record["artifact_sha256"] = digest
    record["agent_status"] = recovered.get("agent_status")
    agent = read(recovered["attempt_dir"] / "attempt.json")["data"]["agent_01"]
    if native:
        validate_native_agent(agent, args.max_agent_steps)
        record["native_agent"] = {k: agent[k] for k in ("framework", "agent_version", "turn_cap", "steps", "status")}
    record["agent_cost"] = {key: agent[key] for key in ("steps", "tool_calls", "usage", "wall_time_ms")}
    save(record_path, record)
    test = await run_test(client, runtime, run, args, run_dir, task, output, artifact)
    record["test"] = test
    if test["status"] == "pass" and test["exit"] == 0:
        record["status"] = "complete"
    elif test["status"] == "fail" and test["exit"] not in (0, None):
        record["status"] = "complete"
    else:
        record["status"] = "inconclusive"
    save(record_path, record)
    return record


async def execute(protocol_doc, run_dir, args, concurrency, *, canary=False,
                  per_model_concurrency=None, shared_slots=None):
    models = protocol_doc["maintainer_models"]
    native = protocol_doc.get("framework") == "codex-native"
    args.native_future = native
    if native:
        if protocol_doc["native_codex"] != native_identity():
            raise ValueError("native implementation differs from frozen declaration")
        if protocol_doc["native_routes"] != native_routes(run_dir, models):
            raise ValueError("native routes differ from frozen declaration")
        if args.agent_timeout_sec != protocol_doc["agent_timeout_sec"]:
            raise ValueError("native agent timeout differs from frozen declaration")
        if args.max_agent_steps != protocol_doc["max_agent_steps"]:
            raise ValueError("native assistant-turn cap differs from frozen declaration")
        if protocol_doc.get("reference_run") and protocol_doc["reference_protocol_sha256"] != sha_file(
                Path(protocol_doc["reference_run"]) / "future-protocol.json"):
            raise ValueError("native reference declaration changed")
        args.future_protocol_sha256 = sha_file(run_dir / "future-protocol.json")
    slots = shared_slots
    if slots is None:
        shared = asyncio.Semaphore(concurrency)
        slots = {model: (asyncio.Semaphore(per_model_concurrency)
                         if per_model_concurrency is not None else shared) for model in models}
    # The shell harness uses threads for blocking model API requests.
    if not native and per_model_concurrency is not None:
        asyncio.get_running_loop().set_default_executor(ThreadPoolExecutor(max_workers=concurrency))
    scheduling = {"concurrency": concurrency, "per_model_concurrency": per_model_concurrency}
    if shared_slots is not None:
        scheduling["concurrency_scope"] = "campaign"
    print(json.dumps({"scheduling": scheduling}), flush=True)
    runtime, _ = engine._load_runtime_config(args)
    run = engine._run_dict(run_dir, runtime, args)
    if native:
        client = engine.TCloudClient(
            runtime["base_url"], runtime["token"], runtime["cluster"], [runtime["owner"]],
            timeout_seconds=float(args.ttl + 600), connection_limit=concurrency,
        )
        await client.__aenter__()
    else:
        client = await engine._open_client(args, runtime)
    tasks = protocol_doc["tasks"]
    if canary:
        selected = {}
        for task in tasks:
            selected.setdefault((task["model"], task.get("builder_base") == REFERENCE), task)
        tasks = list(selected.values())

    # Isolate run-owned names; the engine destroys its own cells in finally.
    # Never sweep other runs' v7f sandboxes.
    async def one(task):
        async with slots[task["model"]]:
            try:
                print(json.dumps({"start": {"family": task["family"], "future": task["future"], "model": task["model"]}}), flush=True)
                result = await run_task(client, runtime, run, args, run_dir, task,
                                        cache.get((task["builder_model"], task["family"])))
                print(json.dumps({"done": {"family": task["family"], "future": task["future"],
                                           "model": task["model"], "status": result.get("status"),
                                           "test": (result.get("test") or {}).get("status")}}), flush=True)
                return result
            except Exception as error:
                print(json.dumps({"error": {"family": task["family"], "future": task["future"],
                                            "model": task["model"], "error": f"{type(error).__name__}: {error}"}}), flush=True)
                return {"family": task["family"], "future": task["future"], "model": task["model"],
                        "builder_model": task["builder_model"], "status": "inconclusive",
                        "error": f"{type(error).__name__}: {error}"}

    # Isolate native future dispatch from legacy builder processes, whose engine is frozen.
    budget = _FUTURE_TURN_CAP.set(args.max_agent_steps) if native else None
    if native:
        engine.run_native_codex = _native_future_dispatch
    try:
        for task in {(t["family"], t["future"]): t for t in tasks}.values():
            make_test_suite(run_dir, task)
        cache = canonical_artifacts(run_dir, tasks, {})
        results = await asyncio.gather(*(one(task) for task in tasks))
    finally:
        if budget is not None:
            _FUTURE_TURN_CAP.reset(budget)
        await client.__aexit__(None, None, None)
    counts = {}
    for row in results:
        counts[row.get("status", "unknown")] = counts.get(row.get("status", "unknown"), 0) + 1
    summary = {"schema_version": "spaghetticodebench.v7.future_model_summary.v2",
               "run_dir": str(run_dir.relative_to(ROOT)), "tasks": len(results),
               "max_agent_steps": args.max_agent_steps,
               **scheduling,
               "builder_models": protocol_doc.get("builder_models"),
               "maintainer_models": protocol_doc.get("maintainer_models"),
               "status_counts": counts,
               "complete": counts.get("complete", 0),
               "inconclusive": counts.get("inconclusive", 0),
               "coverage": f"{counts.get('complete', 0)}/{len(results)}",
               "by_builder": dict(__import__('collections').Counter(
                   row.get("builder_model") for row in results)),
               "by_maintainer": dict(__import__('collections').Counter(
                   row.get("model") for row in results))}
    if native:
        summary["framework"] = "codex-native"
        summary["pass"] = sum((row.get("test") or {}).get("status") == "pass" for row in results)
        summary["fail"] = sum((row.get("test") or {}).get("status") == "fail" for row in results)
        summary["imputed"] = sum(row.get("imputed") == "failed_base_zero" for row in results)
    prefix = "canary-" if canary else ""
    save(run_dir / f"{prefix}summary.json", summary)
    save(run_dir / f"{prefix}results.json", {"protocol": protocol_doc, "results": results, "summary": summary})
    print(json.dumps(summary, indent=2), flush=True)
    return 0 if counts.get("complete", 0) == len(results) else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--stage", choices=("declare", "run"), required=True)
    parser.add_argument("--run-dir", type=Path)
    parser.add_argument("--family", action="append")
    parser.add_argument("--future", action="append", type=int)
    parser.add_argument("--model", action="append",
                        help="maintainer model id (repeatable; arbitrary routes allowed)")
    parser.add_argument("--builder", action="append")
    parser.add_argument("--builder-run", action="append", type=Path,
                        help="saved builder run directory (repeatable; newest first)")
    parser.add_argument("--stale-vs", action="append",
                        help="skip futures whose instruction+tests were already measured in this saved run "
                             "(repeatable); keeps only replaced or edited futures")
    parser.add_argument("--include-failed-bases", action="store_true",
                        help="also use bases that fail canonical41 after the repair round")
    parallelism = parser.add_mutually_exclusive_group()
    parallelism.add_argument("--concurrency", type=int, default=4, help="shared cell limit across maintainers")
    parallelism.add_argument("--per-model-concurrency", type=int, help="independent cell limit for each maintainer")
    parser.add_argument("--max-agent-steps", type=int, help="freeze the assistant-turn cap at declaration")
    parser.add_argument("--agent-timeout-sec", type=int, default=1800,
                        help="wall-clock deadline for one agent cell (does not change the turn cap)")
    parser.add_argument("--no-retry-inconclusive", dest="retry_inconclusive",
                        action="store_false", default=True,
                        help="run one pass only; do not retry inconclusive cells")
    parser.add_argument("--retry-delay-sec", type=int, default=30,
                        help="base delay before retrying inconclusive cells (default: 30)")
    parser.add_argument("--reference-control", action="store_true", help="include the canonical reference41 as a cost control")
    parser.add_argument("--reference-run", type=Path,
                        help="reuse finished ref41 cells from this run instead of executing them")
    parser.add_argument("--canary", action="store_true", help="run one selected base and reference (if present) per maintainer")
    parser.add_argument("--allow-nested-run", action="store_true",
                        help="allow resuming an archived run directory below runs/")
    args = parser.parse_args()
    if args.concurrency < 1 or (args.per_model_concurrency is not None and args.per_model_concurrency < 1):
        parser.error("concurrency must be positive")
    if args.per_model_concurrency is not None and args.stage != "run":
        parser.error("--per-model-concurrency is a runtime setting; use it with --stage run")
    if args.max_agent_steps is not None and (args.stage != "declare" or args.max_agent_steps < 1):
        parser.error("--max-agent-steps must be positive and set at declaration")
    if args.reference_control and args.stage != "declare":
        parser.error("--reference-control must be set at declaration")
    if args.canary and args.stage != "run":
        parser.error("--canary requires --stage run")
    family_selection = args.family
    if args.stage == "declare":
        if args.run_dir:
            run_dir = args.run_dir.resolve()
            if not run_dir.is_relative_to(ROOT):
                parser.error("--run-dir must be inside the release root")
            run_dir.mkdir(parents=True, exist_ok=True)
        else:
            from datetime import datetime, timezone
            import uuid
            run_dir = ROOT / "runs" / f"v7-futures-{datetime.now(timezone.utc):%Y%m%dT%H%M%SZ}-{uuid.uuid4().hex[:8]}"
            run_dir.mkdir(parents=True, exist_ok=False)
        runs = [r.resolve() for r in args.builder_run] if args.builder_run else None
        tasks = tasks_for(family_selection, args.future, args.model, args.builder,
                          include_failed_bases=args.include_failed_bases, stale_vs=args.stale_vs,
                          reference_archives=run_dir / "reference-bases" if args.reference_control else None,
                          builder_runs=runs)
        reference_run = args.reference_run.resolve() if args.reference_run else None
        if reference_run is not None:
            if not args.reference_control:
                parser.error("--reference-run requires --reference-control")
            tasks = share_reference(tasks, run_dir, reference_run)
        doc = protocol(tasks, run_dir, args.concurrency,
                       args.max_agent_steps or DEFAULT_AGENT_STEPS, reference_run)
        protocol_path = run_dir / "future-protocol.json"
        if protocol_path.is_file():
            # Resume an existing future run only when its frozen declaration is
            # identical; never resample a declared cell set.
            if read(protocol_path) != doc:
                raise ValueError(
                    f"future run directory exists with a different declaration: {run_dir.relative_to(ROOT)}")
            print(json.dumps({"run_dir": str(run_dir.relative_to(ROOT)),
                              "protocol": str(protocol_path.relative_to(ROOT)),
                              "tasks": len(tasks), "models": doc["models"],
                              "resumed": True, "model_calls": 0}))
            return 0
        save(protocol_path, doc)
        print(json.dumps({"run_dir": str(run_dir.relative_to(ROOT)),
                          "protocol": str(protocol_path.relative_to(ROOT)),
                          "tasks": len(tasks), "models": doc["models"], "model_calls": 0}))
        return 0
    if not args.run_dir:
        parser.error("run requires --run-dir")
    run_dir = args.run_dir.resolve()
    if run_dir.parent != (ROOT / "runs").resolve() and not args.allow_nested_run:
        raise ValueError("run directory must be a direct child of SpaghettiCodeBench-v7/runs")
    doc = read(run_dir / "future-protocol.json")
    if doc.get("schema_version") != "spaghetticodebench.v7.future_model_protocol.v2":
        raise ValueError("unsupported future protocol")
    concurrency = (args.concurrency if args.per_model_concurrency is None
                   else args.per_model_concurrency * len(doc["maintainer_models"]))
    engine_args = rb.engine_args(run_dir, concurrency, tuple(doc["models"]))
    engine_args = [x for x in engine_args if x not in ("--no-progress",)]
    engine_args.append("--no-progress")
    engine_options = engine.build_parser().parse_args(engine_args)
    engine_options.max_agent_steps = doc.get("max_agent_steps", DEFAULT_AGENT_STEPS)
    engine_options.agent_timeout_sec = args.agent_timeout_sec
    # Allow readiness, agent execution and artifact downloads without expiring
    # a live cell. This also bounds leaks from ambiguous create failures.
    engine_options.ttl = max(3600, args.agent_timeout_sec * 2)
    # A reasoning maintainer on a large repository can exceed the 300 s default
    # for one model call; a timeout is not retried by the engine and leaves no
    # snapshot, so it is an infrastructure loss rather than an outcome.
    engine_options.api_timeout_sec = 900
    attempt = 0
    while True:
        code = asyncio.run(execute(doc, run_dir, engine_options, concurrency, canary=args.canary,
                                   per_model_concurrency=args.per_model_concurrency))
        if code == 0 or not args.retry_inconclusive:
            return code
        summary_path = run_dir / (("canary-" if args.canary else "") + "summary.json")
        try:
            counts = read(summary_path).get("status_counts", {})
        except (OSError, json.JSONDecodeError):
            return code
        if counts.get("inconclusive", 0) == 0:
            return code
        attempt += 1
        delay = min(max(1, args.retry_delay_sec) * (2 ** min(attempt - 1, 4)), 300)
        print(json.dumps({"retry_inconclusive": counts, "attempt": attempt,
                          "delay_sec": delay}), flush=True)
        time.sleep(delay)


if __name__ == "__main__":
    raise SystemExit(main())
