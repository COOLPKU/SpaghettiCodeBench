#!/usr/bin/env python3
"""Measure the structural burden ratio B/Bref41 for one repository snapshot.

B = 1 + L + D/40 + E + C over the declared whole-program source selection.
The candidate may be a directory or a .tar.gz snapshot; the reference is the
family's canonical41 app directory.

Examples:
  python measure_snapshot.py --family mt02 --model deepseek \
      --candidate candidate.tar.gz \
      --reference ../private/references/mt02-builder/round-41/app
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import shutil
import sys
import tarfile
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RULES = HERE / "measurement_rules_all_family_v2.json"
sys.path.insert(0, str(HERE))

import repo_burden_features as features  # noqa: E402
import repo_burden_study as metric  # noqa: E402

_original_bash_tree = features._bash_tree
BASH_COMPAT_VERSION = "v7-bash-case-glob-parser-projection-v1"


def _bash_compat_tree(parser, source):
    """Validate Bash bytes natively, then apply same-length parser projections."""
    import re
    import subprocess

    tree = parser.parse(source)
    if not tree.root_node.has_error:
        return tree.root_node, [], [], []
    patterns = [
        (re.compile(rb'build/"\$profile"/\*'),
         lambda m: b"build/?$profile?/*", "quoted-profile-case-glob"),
        (re.compile(rb"\*\\\]\*\)"),
         lambda m: b"*??*)", "escaped-close-case-glob"),
        (re.compile(rb"\$\{([A-Za-z_][A-Za-z0-9_]*)%\\\]([}]?)"),
         lambda m: b"${" + m.group(1) + b"%??" + m.group(2),
         "escaped-close-parameter-trim"),
    ]
    projected = bytearray(source)
    for regex, replace, _ in patterns:
        for match in regex.finditer(source):
            replacement = replace(match)
            if len(replacement) != len(match.group()):
                return _original_bash_tree(parser, source)
            projected[match.start():match.end()] = replacement
    if [i for i, b in enumerate(source) if b == 10] != [i for i, b in enumerate(projected) if b == 10]:
        return _original_bash_tree(parser, source)
    policy = json.loads(RULES.read_text())["bash_validator"]
    try:
        native = subprocess.run(
            [policy["path"], "--noprofile", "--norc", "-n"], input=source,
            capture_output=True, timeout=policy["per_file_timeout_sec"],
            env={"PATH": os.defpath, "BASH_ENV": "/dev/null", "ENV": "/dev/null", "LC_ALL": "C"})
    except (OSError, subprocess.TimeoutExpired):
        return _original_bash_tree(parser, source)
    if native.returncode != 0:
        return _original_bash_tree(parser, source)
    normalized = parser.parse(bytes(projected))

    def error_nodes(tree):
        pending, found = [tree.root_node], []
        while pending:
            node = pending.pop()
            if node.is_error or node.is_missing:
                found.append(node)
            pending.extend(reversed(node.children))
        return found

    # Generic same-length fallback: for constructs the pinned tree-sitter build
    # still rejects, blank the offending byte ranges (keeping newlines) and
    # re-parse. Native bash -n has already validated the untouched bytes.
    errors = error_nodes(normalized)
    for _ in range(8):
        if not errors:
            break
        patched = bytearray(projected)
        for node in errors:
            for offset in range(node.start_byte, node.end_byte):
                if patched[offset] != 10:
                    patched[offset] = 32
        projected = patched
        normalized = parser.parse(bytes(projected))
        errors = error_nodes(normalized)
    if errors:
        return _original_bash_tree(parser, source)
    return normalized.root_node, [], [], []


features._bash_tree = _bash_compat_tree


def unpack(snapshot: Path, workdir: Path) -> Path:
    if snapshot.is_dir():
        return snapshot
    target = workdir / "app"
    target.mkdir()
    with tarfile.open(snapshot) as tar:
        tar.extractall(target, filter="data")
    return target


def burden_for(root: Path, family: str, role: str, model: str, out: Path) -> dict:
    metric.OUT = out
    rules = {k: v for k, v in metric.RULES["c"].items()
             if k not in {"family_overrides", "project_includes", "interpretation"}}
    metric.c_configuration = lambda _state: dict(rules)
    state = {"id": f"measure/{family}/{model}/{role}", "family": family, "model": model,
             "round": 41, "role": role, "collection": "release-static",
             "source": str(root)}
    metric.measure_state(state)
    key = hashlib.sha256(state["id"].encode()).hexdigest()
    raw = json.loads((out / "states" / f"{key}.json").read_text())
    values = raw.get("features") or {}
    if raw.get("status") != "pass" or not values.get("complete"):
        return {"status": raw.get("status"), "errors": raw.get("errors", [])}
    burden = 1 + values["L"] + values["D"] / 40 + values["E"] + values["C"]
    return {"status": "pass", "L": values["L"], "D": values["D"], "E": values["E"],
            "C": values["C"], "B": burden, "files": (raw.get("scope") or {}).get("files"),
            "languages": sorted({entry["language"] for entry in raw.get("files", [])})}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", required=True)
    parser.add_argument("--model", required=True)
    parser.add_argument("--candidate", required=True, type=Path)
    parser.add_argument("--reference", required=True, type=Path)
    parser.add_argument("--out", type=Path, help="raw state directory (default: temp)")
    args = parser.parse_args()

    holder = tempfile.TemporaryDirectory() if args.out is None else None
    workroot = Path(holder.name) if holder else args.out
    workroot.mkdir(parents=True, exist_ok=True)
    try:
        candidate_root = unpack(args.candidate, workroot)
        reference = burden_for(args.reference, args.family, "reference41", args.model, workroot / "raw")
        candidate = burden_for(candidate_root, args.family, "candidate41", args.model, workroot / "raw")
    finally:
        if holder:
            holder.cleanup()

    ratio = None
    if reference.get("status") == "pass" and candidate.get("status") == "pass" and reference["B"]:
        ratio = candidate["B"] / reference["B"]
    result = {"family": args.family, "model": args.model,
              "formula": "B = 1 + L + D/40 + E + C; ratio = B_candidate / B_reference41",
              "bash_parser_projection": BASH_COMPAT_VERSION,
              "reference": reference, "candidate": candidate, "ratio": ratio,
              "status": "pass" if ratio is not None else "inconclusive"}
    print(json.dumps(result, indent=2))
    return 0 if ratio is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
