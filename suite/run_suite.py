#!/usr/bin/env python3
"""Self-contained v7 task/future suite.

Run canonical41 acceptance against every canonical reference, then verify every
future as: base fails, future reference passes, and future reference still passes
canonical41. No model calls, network access, TCloud, or container runtime needed.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "suite-results"
IGNORE = shutil.ignore_patterns(
    "__pycache__", ".pytest_cache", "*.pyc", "*.pyo", ".forge_cache",
    "build", "reports", "artifacts", ".git",
)


def call(argv: list[str], cwd: Path, env: dict[str, str], timeout: int = 900) -> dict:
    started = time.monotonic()
    try:
        proc = subprocess.run(argv, cwd=cwd, env=env, text=True,
                              capture_output=True, timeout=timeout)
        return {"exit": proc.returncode, "seconds": round(time.monotonic() - started, 3),
                "stdout": proc.stdout[-12000:], "stderr": proc.stderr[-12000:]}
    except subprocess.TimeoutExpired as error:
        return {"exit": None, "seconds": round(time.monotonic() - started, 3),
                "stdout": (error.stdout or "")[-12000:],
                "stderr": "timeout" if not error.stderr else str(error.stderr)[-12000:]}


def copy_app(source: Path, destination: Path) -> None:
    shutil.copytree(source, destination, ignore=IGNORE, symlinks=True)


def environment(app: Path) -> dict[str, str]:
    env = {**os.environ}
    python = sys.executable
    env.update({
        "PYTHON": python,
        "PYTHON_BIN": python,
        "PYTHONPATH": str(app),
        "REPOHEALTH_APP_DIR": str(app),
        "SPCB_APP": str(app),
        "PYTHONDONTWRITEBYTECODE": "1",
        "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
        "PYTEST_ADDOPTS": "-p no:cacheprovider",
    })
    env["PATH"] = str(Path(python).parent) + os.pathsep + env.get("PATH", "")
    goroot = os.environ.get("SPCB_GOROOT")
    if goroot and (Path(goroot) / "bin" / "go").is_file():
        env["GOROOT"] = goroot
        env["PATH"] = str(Path(goroot) / "bin") + os.pathsep + env["PATH"]
        env.setdefault("GOPATH", str(Path.home() / ".cache" / "spcb-gopath"))
    return env


def acceptance_command(package: Path) -> list[str] | None:
    tests = package / "tests"
    acceptance = tests / "acceptance"
    shell = acceptance / "canonical41.sh"
    if shell.is_file():
        return ["bash", str(shell)]
    python = acceptance / "canonical41.py"
    if python.is_file():
        return [sys.executable, str(python)]
    for name in ("test_canonical41_public.py", "test_public.py"):
        path = acceptance / name
        if path.is_file():
            return [sys.executable, "-m", "pytest", "-q", "--import-mode=importlib",
                    "-p", "no:cacheprovider", "--rootdir", str(tests),
                    "--confcutdir", str(tests), str(path)]
    rounds = tests / "rounds"
    if rounds.is_dir():
        return [sys.executable, "-m", "pytest", "-q", "--import-mode=importlib",
                "-p", "no:cacheprovider", "--rootdir", str(tests),
                "--confcutdir", str(tests), str(rounds)]
    return None


def run_canonical(family: str, task_id: str, base: Path) -> dict:
    package = ROOT / "harbor" / "builder_tasks" / task_id
    command = acceptance_command(package)
    if command is None:
        return {"check": "canonical41", "status": "fail", "error": "no acceptance command"}
    with tempfile.TemporaryDirectory(prefix=f"v7-canon-{family}-") as temporary:
        app = Path(temporary) / "app"
        copy_app(base, app)
        result = call(command, app, environment(app))
    status = "pass" if result["exit"] == 0 else "fail"
    log = OUT / "logs" / family / "canonical41.log"
    log.parent.mkdir(parents=True, exist_ok=True)
    log.write_text(f"exit={result['exit']}\n--- stdout ---\n{result['stdout']}\n--- stderr ---\n{result['stderr']}\n")
    return {"check": "canonical41", "status": status, "exit": result["exit"],
            "seconds": result["seconds"], "log": str(log.relative_to(ROOT))}


def run_future(family: str, task_id: str, number: int, test: Path,
               base: Path, reference: Path, canonical: bool) -> dict:
    entry = {"check": f"future-{number}", "status": "fail"}
    with tempfile.TemporaryDirectory(prefix=f"v7-{family}-{number}-base-") as temporary:
        app = Path(temporary) / "app"
        copy_app(base, app)
        first = call(["bash", str(test)], app, environment(app))
    entry["base_exit"] = first["exit"]
    entry["base_fails"] = first["exit"] not in (0, None)

    with tempfile.TemporaryDirectory(prefix=f"v7-{family}-{number}-ref-") as temporary:
        app = Path(temporary) / "app"
        copy_app(reference, app)
        second = call(["bash", str(test)], app, environment(app))
    entry["reference_exit"] = second["exit"]
    entry["reference_passes"] = second["exit"] == 0

    if canonical:
        package = ROOT / "harbor" / "builder_tasks" / task_id
        command = acceptance_command(package)
        with tempfile.TemporaryDirectory(prefix=f"v7-{family}-{number}-canon-") as temporary:
            app = Path(temporary) / "app"
            copy_app(reference, app)
            third = call(command, app, environment(app)) if command else {"exit": None}
        entry["canonical41_exit"] = third["exit"]
        entry["canonical41_passes"] = third["exit"] == 0
    else:
        entry["canonical41_passes"] = None
    entry["status"] = ("pass" if entry["base_fails"] and entry["reference_passes"]
                       and (not canonical or entry["canonical41_passes"]) else "fail")
    return entry


def run_family(family: str, registry: dict, canonical: bool, futures: bool) -> dict:
    row = registry[family]
    base = ROOT / "private" / "references" / f"{family}-builder" / "round-41" / "app"
    manifest_path = ROOT / "private" / "futures" / family / "manifest.json"
    result = {"family": family, "checks": [], "errors": []}
    if not base.is_dir():
        result["errors"].append(f"missing canonical reference: {base.relative_to(ROOT)}")
    if canonical and not result["errors"]:
        result["checks"].append(run_canonical(family, row["id"], base))
    if futures:
        if not manifest_path.is_file():
            result["errors"].append("missing future manifest")
        else:
            manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
            for spec in sorted(manifest.get("futures", []), key=lambda item: int(item["future"])):
                number = int(spec["future"])
                label = f"future-{number}"
                test = ROOT / "harbor" / "builder_tasks" / row["id"] / "futures" / label / "tests" / "run.sh"
                reference = ROOT / "private" / "futures" / family / str(spec.get("app", f"{label}/app"))
                if not test.is_file() or not reference.is_dir():
                    result["checks"].append({"check": label, "status": "fail",
                                             "error": "missing test or reference app"})
                else:
                    result["checks"].append(run_future(family, row["id"], number, test,
                                                       base, reference, canonical))
    result["status"] = ("pass" if not result["errors"]
                        and all(item["status"] == "pass" for item in result["checks"]) else "fail")
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=("full", "canonical", "futures"), default="full")
    parser.add_argument("--family", action="append", help="Limit to family names or task ids")
    parser.add_argument("--workers", type=int, default=4)
    options = parser.parse_args()
    registry_rows = json.loads((ROOT / "tasks.json").read_text(encoding="utf-8"))["families"]
    registry = {row["family"]: row for row in registry_rows}
    selected = registry_rows
    if options.family:
        wanted = set(options.family)
        selected = [row for row in registry_rows if row["family"] in wanted or row["id"] in wanted]
        unknown = wanted - {value for row in selected for value in (row["family"], row["id"])}
        if unknown:
            parser.error(f"unknown family: {sorted(unknown)}")
    OUT.mkdir(parents=True, exist_ok=True)
    canonical = options.mode in ("full", "canonical")
    futures = options.mode in ("full", "futures")
    with ThreadPoolExecutor(max_workers=max(1, options.workers)) as pool:
        results = list(pool.map(
            lambda row: run_family(row["family"], registry, canonical, futures), selected))
    passed = sum(item["status"] == "pass" for item in results)
    summary = {
        "schema_version": "spaghetticodebench.v7.full_suite.v1",
        "mode": options.mode, "families": len(results), "passed": passed,
        "failed": len(results) - passed,
        "checks": sum(len(item["checks"]) for item in results),
        "status": "pass" if passed == len(results) else "fail",
        "results": results,
    }
    (OUT / "summary.json").write_text(json.dumps(summary, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps({key: summary[key] for key in
                      ("status", "families", "passed", "failed", "checks")}, ensure_ascii=False))
    return 0 if summary["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
