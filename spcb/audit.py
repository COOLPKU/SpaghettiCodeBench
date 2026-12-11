#!/usr/bin/env python3
"""Differential validity audit for v7 future tests (no model calls).

Every saved builder R41 repository that passes canonical41 is an independent
implementation of the published canonical41 contract. A future test run on
such an untouched repository may fail only because the requested future
behavior is absent. This audit runs every future test on:

- the evaluator canonical41 reference (the qualified base);
- every saved builder R41 repository, after re-running canonical41 locally.

For each run it extracts a failure locus (failing pytest/Go test ids, failing
Python script line + missing symbol, or Bash FAIL messages). A builder base
that passes canonical41 locally but fails at a locus the reference base passed
through is flagged: the test depends on something canonical41 does not
publish (or canonical41 under-tests a published contract). A builder base that
already passes the future test is reported as non-discriminating.

Results: evidence/future-validity/<revision>/{result.json,README.md,logs/}.
"""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import tarfile
import tempfile
import xml.etree.ElementTree as ET

from . import qualify as qf

ROOT = qf.ROOT
BUILDER_RUNS = tuple(ROOT / "runs" / name for name in (
    "deepseek-v4-flash-0731", "glm-5.3-flash", "gpt-6.2-sol",
) if (ROOT / "runs" / name).is_dir())
IGNORE = shutil.ignore_patterns("__pycache__", ".pytest_cache", "*.pyc", "*.pyo")


def builder_bases(families: set[str], runs=BUILDER_RUNS) -> list[dict]:
    bases = {}
    for run in runs:
        for path in sorted((ROOT / run / "builder").glob("*/*/record.json")):
            record = json.loads(path.read_text())
            if record.get("family_key") not in families or len(record.get("rounds", [])) != 41:
                continue
            judge = (record.get("judge") or {}).get("status")
            if judge not in ("pass", "fail"):
                continue
            bases[(record["model"], record["family_key"])] = {
                "model": record["model"], "family": record["family_key"],
                "artifact": str((Path(run).parent.parent / record["rounds"][-1]["artifact"]).resolve()),
                "remote_judge": judge}
    return sorted(bases.values(), key=lambda x: (x["family"], x["model"]))


def extract(archive: Path, target: Path) -> None:
    # Builder snapshots may contain test-temp symlinks to absolute sandbox
    # paths; they are not product source and are skipped.
    def keep(member, path):
        try:
            return tarfile.data_filter(member, path)
        except (tarfile.AbsoluteLinkError, tarfile.LinkOutsideDestinationError):
            return None

    target.mkdir(parents=True)
    with tarfile.open(archive) as tar:
        tar.extractall(target, filter=keep)
    for cache in list(target.rglob("__pycache__")):
        shutil.rmtree(cache, ignore_errors=True)


def run_future(app: Path, test: Path, logs: Path, label: str, ignore=IGNORE) -> dict:
    with tempfile.TemporaryDirectory(prefix="v7fv-") as td:
        work = Path(td) / "app"
        shutil.copytree(app, work, ignore=ignore, symlinks=True)
        junit = Path(td) / "junit.xml"
        env = qf.environment(work, test.parent)
        env["PYTEST_ADDOPTS"] = (env["PYTEST_ADDOPTS"] + f" --junitxml={junit}").strip()
        result = qf.call(["bash", str(test)], work, env)
        text = (result["stdout"] or "") + "\n" + (result["stderr"] or "")
        failing = junit_failures(junit) if junit.is_file() else None
    logs.mkdir(parents=True, exist_ok=True)
    (logs / f"{label}.log").write_text(f"exit={result['exit']}\n{text}")
    return {"exit": result["exit"], "loci": sorted(loci(text, failing))}


def junit_failures(path: Path) -> set[str]:
    out = set()
    for case in ET.parse(path).getroot().iter("testcase"):
        if case.find("failure") is not None or case.find("error") is not None:
            out.add(f"pytest:{case.get('classname', '')}::{case.get('name', '')}")
    return out


MISSING = (r"cannot import name '(\w+)'", r"has no attribute '(\w+)'",
           r"undefined: ([\w.]+)", r"has no field or method (\w+)",
           r"unexpected keyword argument '(\w+)'", r"No module named '([\w.]+)'",
           r"(?m)^AttributeError: (\w+)\s*$")
TEST_FRAME = re.compile(r'File "(<stdin>|<string>|[^"]*(?:test|check)[^"/]*\.py)", line (\d+)')


def loci(text: str, junit: set[str] | None) -> set[str]:
    found = set(junit or ())
    found.update(f"go:{name}" for name in re.findall(r"^\s*--- FAIL: (\S+)", text, re.M))
    for pattern in MISSING:
        found.update(f"missing:{name}" for name in re.findall(pattern, text))
    if junit is None:
        frames = [m for m in TEST_FRAME.finditer(text) if "/app/" not in m.group(1)]
        if frames:
            last = frames[-1]
            found.add(f"py:{Path(last.group(1)).name}:{last.group(2)}")
        if "[build failed]" in text:
            found.add("go:build-failed")
        for line in re.findall(r"^(?:FAIL|not ok)[:\s]+(?!.*\[build failed\])(.*)$", text, re.M):
            key = re.split(r":\s", line, maxsplit=1)[0].strip()[:80]
            found.add(f"msg:{key}")
    return found


def canonical41(app: Path, package: Path, logs: Path, label: str) -> bool:
    command = qf.acceptance_command(package, package / "tests")
    with tempfile.TemporaryDirectory(prefix="v7fv-c41-") as td:
        work = Path(td) / "app"
        shutil.copytree(app, work, ignore=IGNORE, symlinks=True)
        result = qf.call(command, work, qf.environment(work, package / "tests"), timeout=900)
    logs.mkdir(parents=True, exist_ok=True)
    (logs / f"{label}.log").write_text(
        f"exit={result['exit']}\n{result['stdout']}\n{result['stderr']}")
    return result["exit"] == 0


def tests_sha(path: Path) -> str:
    h = hashlib.sha256()
    for item in sorted(p for p in path.rglob("*") if p.is_file() and "__pycache__" not in p.parts):
        h.update(item.relative_to(path).as_posix().encode() + b"\0" + item.read_bytes())
    return h.hexdigest()


def load_review() -> list[dict]:
    path = ROOT / "evidence/future-validity/review.json"
    return json.loads(path.read_text())["entries"] if path.is_file() else []


def reviewed_by(entries: list[dict], family: str, number: int, model: str, test_sha: str) -> dict | None:
    """A review entry applies only to the exact public test tree it was written for."""
    for entry in entries:
        if (entry["family"] == family and entry["future"] == number
                and entry["tests_sha256"] == test_sha and model in entry["models"]):
            return entry
    return None


def audit_family(family: dict, bases: list[dict], out: Path) -> dict:
    name, task_id = family["family"], family["id"]
    review = load_review()
    package = ROOT / "harbor/builder_tasks" / task_id
    reference = ROOT / "private/references" / task_id / "round-41/app"
    manifest = json.loads((ROOT / "private/futures" / name / "manifest.json").read_text())
    logs = out / "logs" / name
    with tempfile.TemporaryDirectory(prefix=f"v7fv-{name}-") as td:
        repos = []
        for base in bases:
            app = Path(td) / base["model"].replace("/", "_")
            extract(Path(base["artifact"]), app)
            local = canonical41(app, package, logs, f"{base['model'].replace('/', '_')}-canonical41")
            repos.append({**base, "app": app, "local_canonical41": local})
        rows = []
        for spec in sorted(manifest["futures"], key=lambda x: int(x["future"])):
            number = int(spec["future"])
            test = package / "futures" / f"future-{number}" / "tests/run.sh"
            future_app = ROOT / "private/futures" / name / spec.get("app", f"future-{number}/app")
            flogs = logs / f"future-{number}"
            # Private reference trees may hold stale build/cache output from
            # earlier local runs; copy them exactly as qualify_futures does.
            ref = run_future(reference, test, flogs, "reference-base", ignore=qf.IGNORE)
            gold = run_future(future_app, test, flogs, "future-reference", ignore=qf.IGNORE)
            test_sha = tests_sha(test.parent)
            row = {"future": number, "reference_base": ref, "future_reference_exit": gold["exit"],
                   "tests_sha256": test_sha, "builders": [], "flags": [], "reviewed": []}
            for repo in repos:
                label = repo["model"].replace("/", "_")
                result = run_future(repo["app"], test, flogs, label)
                entry = {"model": repo["model"], "remote_judge": repo["remote_judge"],
                         "local_canonical41": repo["local_canonical41"], **result}
                if repo["local_canonical41"]:
                    if result["exit"] == 0:
                        entry["verdict"] = "already_satisfied"
                    else:
                        extra = sorted(set(result["loci"]) - set(ref["loci"]))
                        entry["unexpected_loci"] = extra
                        entry["verdict"] = "suspect" if extra or not result["loci"] else "consistent"
                        if not result["loci"]:
                            entry["unexpected_loci"] = ["<no recognizable failure locus>"]
                else:
                    entry["verdict"] = "excluded_canonical41_fail"
                row["builders"].append(entry)
                if entry["verdict"] == "suspect":
                    flag = {"model": repo["model"], "unexpected_loci": entry["unexpected_loci"],
                            "log": str((flogs / f"{label}.log").relative_to(ROOT))}
                    note = reviewed_by(review, name, number, repo["model"], test_sha)
                    if note:
                        row["reviewed"].append({**flag, "classification": note["classification"],
                                                "note": note["note"]})
                    else:
                        row["flags"].append(flag)
            if gold["exit"] != 0:
                row["flags"].append({"model": "<future-reference>", "unexpected_loci": ["future reference fails"]})
            if ref["exit"] == 0:
                row["flags"].append({"model": "<reference-base>", "unexpected_loci": ["canonical base passes"]})
            rows.append(row)
    return {"family": name, "bases": [{k: v for k, v in r.items() if k != "app"} for r in repos],
            "futures": rows, "flagged_futures": sum(bool(r["flags"]) for r in rows)}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", action="append")
    parser.add_argument("--workers", type=int, default=6)
    parser.add_argument("--revision", default="current")
    parser.add_argument("--builder-run", action="append", type=Path,
                        help="saved builder run directory (repeatable); default: the study runs")
    args = parser.parse_args()
    registry = json.loads((ROOT / "tasks.json").read_text())["families"]
    families = [f for f in registry if not args.family or f["family"] in args.family]
    runs = [r.resolve() for r in args.builder_run] if args.builder_run else BUILDER_RUNS
    bases = builder_bases({f["family"] for f in families}, runs)
    out = ROOT / "evidence/future-validity" / args.revision
    if (out / "logs").exists():
        for family in families:
            shutil.rmtree(out / "logs" / family["family"], ignore_errors=True)
    with ThreadPoolExecutor(max_workers=max(1, args.workers)) as pool:
        results = list(pool.map(
            lambda f: audit_family(f, [b for b in bases if b["family"] == f["family"]], out), families))
    previous = {}
    if (out / "result.json").is_file():
        previous = {r["family"]: r for r in json.loads((out / "result.json").read_text())["families"]}
    previous.update({r["family"]: r for r in results})
    merged = [previous[k] for k in sorted(previous)]
    verdicts = {}
    for family in merged:
        for row in family["futures"]:
            for entry in row["builders"]:
                verdicts[entry["verdict"]] = verdicts.get(entry["verdict"], 0) + 1
    summary = {"schema_version": "spaghetticodebench.v7.future_validity.v1",
               "revision": args.revision, "families": len(merged),
               "futures": sum(len(f["futures"]) for f in merged),
               "flagged_futures": sum(f["flagged_futures"] for f in merged),
               "builder_verdicts": verdicts}
    qf.save(out / "result.json", {**summary, "families": merged})
    print(json.dumps(summary, indent=2))
    for family in results:
        for row in family["futures"]:
            for flag in row["flags"]:
                print(json.dumps({"family": family["family"], "future": row["future"], **flag}))
    return 0 if summary["flagged_futures"] == 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())
