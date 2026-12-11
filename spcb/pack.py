#!/usr/bin/env python3
"""Assemble one builder model's saved trajectories into a self-contained pack.

Usage:
  python3 make_model_pack.py --model tokenhub/deepseek-v4.1-flash-1017 \
      --builder-run runs/v7-dual-builders-<id> [--builder-run ...] \
      [--repair-run runs/v7-builder-repair-<id>] \
      [--out runs/<slug>]

The pack layout is the one used by this release:

  runs/<slug>/model.json
  runs/<slug>/builder/<model>/<task-id>/...
  runs/<slug>/repair/<task-id>/...

Only complete 41-round trajectories are copied; when several runs contain the
same family, the first run listed wins. Snapshot bytes and SHA-256 identities are
unchanged; artifact paths inside the copied records are rewritten to the pack.
"""
from __future__ import annotations

import argparse
import json
import re
import shutil
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent.parent
BUILDER = re.compile(r"^runs/[^/]+/builder/([^/]+)/([^/]+)(/.*)?$")
REPAIR = re.compile(r"^runs/[^/]+/builder/([^/]+)/([^/]+)/repair(/.*)?$")


def rewrite(value, base, mode, task):
    """Point a copied record at the pack, preserving bytes and hashes."""
    if not isinstance(value, str):
        return value
    if mode == "repair":
        match = re.match(r".*/builder/[^/]+/([^/]+)/repair(/.*)?$", value)
        if match and match.group(1) == task:
            return f"{base}/repair/{task}/repair{match.group(2) or ''}"
    match = re.match(r".*/builder/([^/]+)/([^/]+)(/.*)?$", value)
    if match and match.group(2) == task:
        return f"{base}/builder/{match.group(1)}/{task}{match.group(3) or ''}"
    return value


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", required=True)
    parser.add_argument("--builder-run", action="append", required=True, type=Path)
    parser.add_argument("--repair-run", action="append", default=[], type=Path)
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()

    quoted = quote(args.model, safe="")
    slug = args.out.name if args.out else args.model.split("/")[-1]
    pack = args.out or ROOT / "runs" / slug
    if pack.exists():
        raise SystemExit(f"refusing to overwrite existing pack: {pack}")
    try:
        base = str(pack.resolve().relative_to(ROOT))
    except ValueError:
        base = str(pack.resolve())
    target = pack / "builder" / quoted
    target.mkdir(parents=True)

    copied = {}
    for run in args.builder_run:
        source = Path(run) / "builder" / quoted
        if not source.is_dir():
            continue
        for task in sorted(source.iterdir()):
            record = task / "record.json"
            if not record.is_file() or task.name in copied:
                continue
            if len(json.loads(record.read_text()).get("rounds", [])) != 41:
                continue
            destination = target / task.name
            shutil.copytree(task, destination)
            copied[task.name] = str(run)
            data = json.loads((destination / "record.json").read_text())
            for item in data.get("rounds", []):
                item["artifact"] = rewrite(item["artifact"], base, "builder", task.name)
            (destination / "record.json").write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    if not copied:
        raise SystemExit(f"no complete trajectories for {args.model}")

    repairs = {}
    repair_sources = list(args.repair_run)
    if not repair_sources:
        # A builder run keeps its own post-41 repairs beside each trajectory.
        repair_sources = list(args.builder_run)
    for run in repair_sources:
        source = Path(run) / "builder" / quoted
        if not source.is_dir():
            continue
        for task in sorted(source.iterdir()):
            record_path = task / "repair" / "record.json"
            if not record_path.is_file() or task.name in repairs:
                continue
            if json.loads(record_path.read_text()).get("status") != "complete":
                continue  # repairs that were declared but not needed
            destination = pack / "repair" / task.name
            destination.mkdir(parents=True)
            shutil.copytree(task / "repair", destination / "repair")
            if (task / "rejudge.json").is_file():
                shutil.copy2(task / "rejudge.json", destination / "rejudge.json")
            record = destination / "repair" / "record.json"
            data = json.loads(record.read_text())
            data["artifact"] = rewrite(data.get("artifact"), base, "repair", task.name)
            data["source_artifact"] = f"{base}/builder/{quoted}/{task.name}/artifacts/round-41.tar.gz"
            record.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
            repairs[task.name] = str(run)

    (pack / "model.json").write_text(json.dumps({
        "model": args.model, "slug": slug,
        "builder_sources": [str(run) for run in args.builder_run],
        "repairs": repairs,
        "note": "Snapshot artifact paths are rewritten to this pack; snapshot bytes and SHA-256 identities are unchanged.",
    }, indent=2) + "\n")
    print(json.dumps({"pack": str(pack), "trajectories": len(copied), "repairs": len(repairs)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
