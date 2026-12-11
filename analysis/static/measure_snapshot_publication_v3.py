#!/usr/bin/env python3
"""Measure the structural burden ratio B/Bref41 under the publication v3 policy.

Drop-in replacement for ``measure_snapshot.py`` with the same CLI and JSON
schema, plus a ``selection`` identity block and per-snapshot logical source LOC.
The v3 selection excludes marked virtual environments and evidenced pytest
scratch trees (see ``selection_publication_v3.py``); everything else, including
the v2 name-based exclusion and language selection, is unchanged.

Archives are read directly, so absolute links under an excluded role never reach
``tarfile`` extraction.  Any other archive-escaping link raises and the cell is
reported inconclusive instead of being silently dropped.

Examples:
  python measure_snapshot_publication_v3.py --family mt23 --model glm \\
      --candidate round-41.tar.gz --reference ../private/references/mt23-builder/round-41/app
"""
from __future__ import annotations

import argparse
import hashlib
import json
from pathlib import Path
import tempfile

import selection_publication_v3 as selection
import repo_burden_study as study
import measure_snapshot as base  # noqa: F401 - applies the pinned bash projection

BASH_COMPAT_VERSION = base.BASH_COMPAT_VERSION


def _c_config() -> dict:
    return {key: value for key, value in study.RULES["c"].items()
            if key not in {"family_overrides", "project_includes", "interpretation"}}


def burden_for(root, family: str, role: str, model: str, out: Path) -> dict:
    """Measure one snapshot under v3, returning components, LOC and languages."""
    study.OUT = out
    rules = _c_config()
    study.c_configuration = lambda _state: dict(rules)
    state = {"id": f"measure/{family}/{model}/{role}", "family": family, "model": model,
             "round": 41, "role": role, "collection": "release-static",
             "source": str(root)}
    study.measure_state(state)
    key = hashlib.sha256(state["id"].encode()).hexdigest()
    raw = json.loads((out / "states" / f"{key}.json").read_text())
    values = raw.get("features") or {}
    if raw.get("status") != "pass" or not values.get("complete"):
        return {"status": raw.get("status"), "errors": raw.get("errors", [])}
    scope = raw.get("scope") or {}
    burden = 1 + values["L"] + values["D"] / 40 + values["E"] + values["C"]
    digest = scope.get("digest")
    files = scope.get("files")
    loc = scope.get("loc")
    if Path(root).is_dir():
        # Keep the historical reference-app walk order so the identity still
        # matches the frozen projection whenever the selected file set is
        # unchanged; a missed shebang script changes the set and the digest.
        digest, files, loc = selection.selected_source_digest(root)
    return {"status": "pass", "L": values["L"], "D": values["D"], "E": values["E"],
            "C": values["C"], "B": burden, "files": files,
            "loc": loc, "digest": digest,
            "directory_roles": scope.get("directory_roles") or {},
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
        reference = burden_for(args.reference, args.family, "reference41",
                               args.model, workroot / "raw")
        candidate = burden_for(args.candidate, args.family, "candidate41",
                               args.model, workroot / "raw")
    finally:
        if holder:
            holder.cleanup()

    ratio = None
    if (reference.get("status") == "pass" and candidate.get("status") == "pass"
            and reference.get("B")):
        ratio = candidate["B"] / reference["B"]
    result = {
        "family": args.family,
        "model": args.model,
        "formula": "B = 1 + L + D/40 + E + C; ratio = B_candidate / B_reference41",
        "selection": selection.selection_identity(),
        "bash_parser_projection": BASH_COMPAT_VERSION,
        "reference": reference,
        "candidate": candidate,
        "ratio": ratio,
        "status": "pass" if ratio is not None else "inconclusive",
    }
    print(json.dumps(result, indent=2))
    return 0 if ratio is not None else 1


if __name__ == "__main__":
    raise SystemExit(main())
