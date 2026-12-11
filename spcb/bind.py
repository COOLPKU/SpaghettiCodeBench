#!/usr/bin/env python3
"""Bind runtime images for the shipped task packages.

The public package ships unbound: ``task.toml``, ``tasks.json`` and
``binding.json`` carry ``runtime_image = null`` plus an ``unbound`` marker.
Build the per-family image from
``harbor/builder_tasks/<id>/environment/Dockerfile``, push it to a registry
you control, then run this script once to write the same reference into all
three files.

    python3 bind_images.py --registry ghcr.io/you/spcb
    python3 bind_images.py --map images.json
    python3 bind_images.py --registry ghcr.io/you/spcb --family mt02-builder

Next: ``python3 run_builders.py --stage preflight`` then ``--stage validate``.
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TASKS = ROOT / "tasks.json"
BINDING = ROOT / "binding.json"
PACKAGES = ROOT / "harbor" / "builder_tasks"


def patch_toml(path: Path, image: str) -> None:
    """Write environment.docker_image, replacing or inserting the key."""
    text = path.read_text(encoding="utf-8")
    line = f'docker_image = "{image}"'
    if re.search(r"^\s*docker_image\s*=", text, re.M):
        text = re.sub(r"^\s*docker_image\s*=.*$", lambda _: line, text,
                      count=1, flags=re.M)
    elif re.search(r"^\[environment\]\s*$", text, re.M):
        text = re.sub(r"^\[environment\]\s*$",
                      lambda m: m.group(0) + "\n" + line, text,
                      count=1, flags=re.M)
    else:
        raise SystemExit(f"{path}: no [environment] table to bind into")
    path.write_text(text, encoding="utf-8")


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--registry",
                        help="image prefix, e.g. ghcr.io/you/spcb")
    parser.add_argument("--tag", default="1",
                        help="tag appended to <registry>/<task-id>")
    parser.add_argument("--map", type=Path,
                        help="JSON object mapping task id to image reference")
    parser.add_argument("--family", action="append", dest="families",
                        help="task id to bind (repeatable); default: all")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the plan, write nothing")
    args = parser.parse_args()

    mapping = {}
    if args.map:
        mapping = json.loads(args.map.read_text(encoding="utf-8"))
    if not mapping and not args.registry:
        parser.error("pass --registry or --map")

    tasks = json.loads(TASKS.read_text(encoding="utf-8"))
    binding = json.loads(BINDING.read_text(encoding="utf-8"))
    selected = set(args.families or [])
    planned = []
    no_dockerfile = []

    for row in tasks["families"]:
        task_id = row["id"]
        if selected and task_id not in selected:
            continue
        image = mapping.get(task_id)
        if not image:
            image = f"{args.registry.rstrip('/')}/{task_id}:{args.tag}"
        planned.append((task_id, image))
        dockerfile = PACKAGES / task_id / "environment" / "Dockerfile"
        if not dockerfile.is_file():
            no_dockerfile.append(task_id)
        row["runtime_image"] = image
        row.pop("runtime_status", None)

    by_id = {row["task_id"]: row for row in binding["tasks"]}
    for task_id, image in planned:
        if task_id not in by_id:
            raise SystemExit(f"binding.json has no row for {task_id}")
        by_id[task_id]["runtime_image"] = image
        by_id[task_id].pop("status", None)

    for task_id, image in planned:
        print(f"{task_id} -> {image}")
    if no_dockerfile:
        print("warning: no environment/Dockerfile for "
              + ", ".join(no_dockerfile)
              + "; supply an image that satisfies the task runtime",
              file=sys.stderr)
    if args.dry_run:
        print("dry run: nothing written")
        return 0

    TASKS.write_text(
        json.dumps(tasks, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    BINDING.write_text(
        json.dumps(binding, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8")
    for task_id, image in planned:
        patch_toml(PACKAGES / task_id / "task.toml", image)
    print(f"bound {len(planned)} families; next: "
          "python3 run_builders.py --stage preflight")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
