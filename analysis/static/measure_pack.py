#!/usr/bin/env python3
"""Measure B/Bref41 for every family in a builder model pack.

Writes a scores.json compatible with report_metrics.py:
  evidence/static-extra/<slug>/scores.json

Usage:
  python3 analysis/static/measure_pack.py --pack runs/hy4-flash \
      --out evidence/static-extra/hy4-flash
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from urllib.parse import quote

ROOT = Path(__file__).resolve().parents[2]
MEASURE = Path(__file__).resolve().parent / "measure_snapshot.py"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pack", required=True, type=Path)
    parser.add_argument("--out", required=True, type=Path)
    parser.add_argument("--python", default=sys.executable)
    args = parser.parse_args()

    pack = args.pack.resolve()
    model = json.loads((pack / "model.json").read_text())["model"]
    registry = {row["family"]: row["id"] for row in
                json.loads((ROOT / "tasks.json").read_text())["families"]}
    records = sorted((pack / "builder" / quote(model, safe="")).glob("*/record.json"))
    if not records:
        raise SystemExit(f"no builder records in {pack}")

    rows = []
    for record_path in records:
        data = json.loads(record_path.read_text())
        family = record_path.parent.name.removesuffix("-builder")
        final = data["rounds"][-1]
        candidate = (ROOT / final["artifact"]).resolve()
        if not candidate.is_file():
            candidate = (pack / final["artifact"]).resolve()
        reference = ROOT / "private/references" / registry[family] / "round-41/app"
        result = subprocess.run(
            [args.python, str(MEASURE), "--family", family, "--model", model,
             "--candidate", str(candidate), "--reference", str(reference)],
            capture_output=True, text=True)
        if result.returncode != 0:
            rows.append({"family": family, "model": model, "status": "fail",
                         "error": result.stderr[-500:]})
            continue
        measured = json.loads(result.stdout)
        rows.append({
            "family": family, "model": model, "status": "pass",
            "artifact_sha256": final["artifact_sha256"],
            "L": measured["candidate"]["L"], "D": measured["candidate"]["D"],
            "E": measured["candidate"]["E"], "C": measured["candidate"]["C"],
            "B": measured["candidate"]["B"],
            "B_reference41": measured["reference"]["B"], "ratio": measured["ratio"],
            "files": measured["candidate"].get("files"),
            "languages": measured["candidate"].get("languages"),
        })
        print(json.dumps({k: rows[-1][k] for k in ("family", "status", "ratio")}), flush=True)

    out = args.out if args.out.is_absolute() else ROOT / args.out
    out.mkdir(parents=True, exist_ok=True)
    payload = {
        "schema_version": "spaghetticodebench.v7.static_pack.v1",
        "formula": "B = 1 + L + D/40 + E + C; ratio = B_candidate / B_reference41",
        "pack": str(pack.relative_to(ROOT)),
        "model": model,
        "measured": sum(row.get("status") == "pass" for row in rows),
        "expected": len(rows),
        "repositories": rows,
    }
    (out / "scores.json").write_text(json.dumps(payload, indent=2) + "\n")
    print(json.dumps({"model": model, "measured": payload["measured"],
                      "expected": payload["expected"]}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
