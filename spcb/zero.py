#!/usr/bin/env python3
"""Count a still-failing builder base as zero maintenance outcomes.

When a builder family keeps failing canonical41 after the allowed repair rounds,
its future cells are not executed. This script materialises them as failed
outcomes (no cost) so the family stays in the denominator, and copies the shared
reference-control cells for that family.

Usage:
  python3 zero_failed_base.py --run-dir runs/<futures-run> \
      --builder-run runs/<builder-run> --family repair-forgekit \
      --model minimax/minimax-m3.1-flash \
      --reference-run evidence/shared-ref41

A run directory without a future protocol is declared from the frozen reference
protocol and the saved builder run first, so never-run families can be zeroed
without executing a model. Re-running is idempotent and never replaces a saved
measured verdict.
"""
from __future__ import annotations

import argparse
import json
import shutil
from pathlib import Path
from urllib.parse import quote

import run_futures as rf

ROOT = rf.ROOT


def cell_identity(record):
    """Fields that identify a saved cell independently of local artifact paths."""
    test = record.get("test") or {}
    return (
        record.get("family"), record.get("future"), record.get("model"),
        record.get("builder_model"), record.get("builder_base"),
        record.get("builder_source"), record.get("builder_artifact_sha256"),
        record.get("instruction_sha256"), record.get("test_sha256"),
        record.get("test_tree_sha256"), record.get("status"),
        record.get("imputed"), test.get("exit"), test.get("status"),
    )


def zero_record(task):
    return {
        "family": task["family"], "future": task["future"], "model": task["model"],
        "builder_model": task["builder_model"], "builder_base": "failed",
        "builder_source": task["builder_source"],
        "builder_artifact_sha256": task["builder_artifact_sha256"],
        "instruction_sha256": task["instruction_sha256"],
        "test_sha256": task["test_sha256"],
        "status": "complete", "imputed": "failed_base_zero",
        "attempts": [], "artifact": None,
        "test": {"exit": 1, "status": "fail",
                 "error": "base still fails canonical41 after allowed repair rounds",
                 "log": None},
    }


def copy_reference(task, run_dir, reference_run):
    relative = (Path("futures") / "ref41" / quote(task["model"], safe="")
                / task["family"] / f"future-{task['future']}")
    source = reference_run / relative
    source_record = source / "record.json"
    if not source_record.is_file():
        raise SystemExit(f"shared reference cell missing: {source}")
    destination = run_dir / relative
    if destination.exists():
        existing = destination / "record.json"
        if (not existing.is_file()
                or cell_identity(json.loads(existing.read_text()))
                != cell_identity(json.loads(source_record.read_text()))):
            raise SystemExit(
                f"refusing to replace a different saved reference cell: {destination}")
        return
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copytree(source, destination)
    copied = json.loads((destination / "record.json").read_text())
    artifact = destination / "snapshots" / "final.tar.gz"
    if artifact.is_file():
        copied["artifact"] = str(artifact.relative_to(ROOT))
    log = (copied.get("test") or {}).get("log")
    if log and (destination / "test" / Path(log).name).is_dir():
        copied["test"]["log"] = str((destination / "test" / Path(log).name).relative_to(ROOT))
    rf.save(destination / "record.json", copied)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run-dir", required=True, type=Path)
    parser.add_argument("--builder-run", required=True, type=Path)
    parser.add_argument("--family", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--reference-run", required=True, type=Path)
    parser.add_argument("--concurrency", type=int, default=10,
                        help="declared cell limit when creating a new run")
    parser.add_argument("--max-agent-steps", type=int, default=20,
                        help="declared turn cap when creating a new run")
    parser.add_argument("--reference-note",
                        help="provenance note stored on a newly declared protocol")
    options = parser.parse_args()

    run_dir = options.run_dir.resolve()
    builder_run = options.builder_run.resolve()
    reference_run = options.reference_run.resolve()
    protocol_path = run_dir / "future-protocol.json"
    task_family = next((row for row in rf.read(ROOT / "tasks.json")["families"]
                        if row["family"] == options.family), None)
    if task_family is None:
        raise SystemExit(f"unknown family: {options.family}")

    record_path = (builder_run / "builder" / quote(options.model, safe="")
                   / task_family["id"] / "record.json")
    record = json.loads(record_path.read_text())
    judges = [record.get("judge") or {}, (record.get("repair") or {}).get("judge") or {}]
    if any(judge.get("status") == "pass" for judge in judges):
        raise SystemExit("builder base passes canonical41; refusing to zero it")

    created = not protocol_path.is_file()
    if created:
        reference_protocol = json.loads(
            (reference_run / "future-protocol.json").read_text())
        maintainers = tuple(reference_protocol["maintainer_models"])
        builder_tasks = rf.tasks_for(
            [options.family], models=maintainers, builders=[options.model],
            include_failed_bases=True, builder_runs=[builder_run])
        reference_tasks = [
            dict(task) for task in reference_protocol["tasks"]
            if task["family"] == options.family
            and task["builder_base"] == rf.REFERENCE]
        if not builder_tasks or not reference_tasks:
            raise SystemExit("could not build zero cells; check the panel and pack")
        for task in reference_tasks:
            task["reference_source"] = str(reference_run)
        protocol = rf.protocol(builder_tasks + reference_tasks, run_dir,
                               options.concurrency, options.max_agent_steps,
                               reference_run)
        if options.reference_note:
            protocol["reference_note"] = options.reference_note
    else:
        protocol = json.loads(protocol_path.read_text())
        if protocol.get("reference_run"):
            builder_tasks = rf.tasks_for(
                [options.family], models=tuple(protocol["maintainer_models"]),
                builders=[options.model], include_failed_bases=True,
                builder_runs=[builder_run])
            reference_tasks = [task for task in protocol["tasks"]
                               if task["builder_base"] == rf.REFERENCE]
        else:
            tasks = rf.tasks_for(
                [options.family], models=tuple(protocol["maintainer_models"]),
                builders=[options.model], include_failed_bases=True,
                builder_runs=[builder_run],
                reference_archives=run_dir / "helpers" / "zero-reference")
            builder_tasks = [task for task in tasks
                             if task["builder_base"] != rf.REFERENCE]
            reference_tasks = [task for task in tasks
                               if task["builder_base"] == rf.REFERENCE]
    if not builder_tasks or not reference_tasks:
        raise SystemExit("could not build zero cells; check the panel and pack")

    declared = {(task["family"], task["future"], task["model"],
                 task["builder_model"]) for task in protocol["tasks"]}
    changed = created
    for task in builder_tasks:
        task["builder_zero"] = "failed_base_zero"
        output = (run_dir / "futures" / quote(task["builder_model"], safe="")
                  / quote(task["model"], safe="") / task["family"]
                  / f"future-{task['future']}")
        cell = output / "record.json"
        if cell.is_file():
            existing = json.loads(cell.read_text())
            if existing.get("imputed") != "failed_base_zero":
                raise SystemExit(f"refusing to replace a measured cell: {cell}")
            expected = zero_record(task)
            if cell_identity(existing) != cell_identity(expected):
                raise SystemExit(f"existing zero cell differs from this base: {cell}")
        else:
            output.mkdir(parents=True, exist_ok=True)
            rf.save(cell, zero_record(task))
        key = (task["family"], task["future"], task["model"], task["builder_model"])
        if key not in declared:
            protocol["tasks"].append(task)
            declared.add(key)
            changed = True

    for task in reference_tasks:
        copy_reference(task, run_dir, reference_run)
        task["reference_source"] = str(reference_run)
        key = (task["family"], task["future"], task["model"], task["builder_model"])
        if key not in declared:
            protocol["tasks"].append(task)
            declared.add(key)
            changed = True

    protocol["task_count"] = len(protocol["tasks"])
    protocol["expected_tasks"] = len(protocol["tasks"])
    entry = {"family": options.family, "model": options.model,
             "reason": "canonical41 still failing after allowed repair rounds"}
    if entry not in protocol.setdefault("zero_failed_bases", []):
        protocol["zero_failed_bases"].append(entry)
        changed = True
    if changed:
        rf.save(protocol_path, protocol)
    print(json.dumps({"family": options.family, "model": options.model,
                      "zero_cells": len(builder_tasks),
                      "reference_cells": len(reference_tasks),
                      "protocol_tasks": len(protocol["tasks"]),
                      "created": created}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
