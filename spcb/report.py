#!/usr/bin/env python3
"""Produce the main metric table for builder models from a futures run.

Input must contain ``future-protocol.json`` and ``budgeted-analysis.json``
(created by ``analyze_budgeted_futures.py``). The table reports the five
protocol metrics for the selected family panel, pooling the fixed maintainer
panel with equal weight.

Usage:
  python3 report_metrics.py evidence/core20-planA
  python3 report_metrics.py runs/<future-run> --subset all30 \
      --markdown docs/table.md --json evidence/table.json
"""
from __future__ import annotations

import argparse
import json
import statistics
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
STATIC_PANELS = (ROOT / "evidence/static", ROOT / "evidence/static/gpt-core20")
REFERENCE = "ref41"


def load_static() -> tuple[dict[tuple[str, str], float], dict[tuple[str, str, str], float]]:
    """(family, model) -> R41 ratio and exact-snapshot ratio."""
    by_family, exact = {}, {}
    extra = sorted((ROOT / "evidence/static-extra").glob("*/scores.json"))
    for panel in list(STATIC_PANELS) + [path.parent for path in extra]:
        path = panel / "scores.json"
        if not path.is_file():
            continue
        doc = json.loads(path.read_text())
        for row in doc.get("repositories") or doc.get("rows") or []:
            if row.get("status") == "pass" and row.get("ratio"):
                by_family.setdefault((row["family"], row["model"]), float(row["ratio"]))
                exact[(row["family"], row["model"], row["artifact_sha256"])] = float(row["ratio"])
    return by_family, exact


def median(values):
    values = [value for value in values if value is not None]
    return statistics.median(values) if values else None


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--json", type=Path)
    parser.add_argument("--markdown", type=Path)
    args = parser.parse_args()

    run_dir = args.run_dir.resolve()
    protocol = json.loads((run_dir / "future-protocol.json").read_text())
    analysis_path = run_dir / "budgeted-analysis.json"
    if not analysis_path.is_file():
        parser.error("missing budgeted-analysis.json; run analyze_budgeted_futures.py first")
    analysis = json.loads(analysis_path.read_text())
    families = None
    cells = [cell for cell in analysis["cells"] if families is None or cell["family"] in families]
    tasks = [task for task in protocol["tasks"] if families is None or task["family"] in families]
    static_family, static_exact = load_static()

    builder_models = sorted({task["builder_model"] for task in tasks} - {REFERENCE})
    judges = defaultdict(dict)
    for task in tasks:
        if task["builder_model"] != REFERENCE:
            judges[task["builder_model"]][task["family"]] = task["builder_final_judge"]

    rows, detail = [], {}
    for builder in builder_models:
        own = [cell for cell in cells if cell["builder_model"] == builder]
        valid = [cell for cell in own if cell["outcome"] in ("pass", "fail")]
        passed = [cell for cell in valid if cell["outcome"] == "pass"]
        ratios = [
            static_exact.get((cell["family"], builder, cell["builder_sha256"]),
                             static_family.get((cell["family"], builder)))
            for cell in valid
        ]
        ratios = [ratio for ratio in ratios if ratio is not None]
        paired = [cell for cell in passed if "steps" in cell["cost_over_ref41"]]
        row = {
            "builder": builder,
            "r41_pass": sum(value == "pass" for value in judges[builder].values()),
            "r41_total": len(judges[builder]),
            "static_mean": statistics.fmean(ratios) if ratios else None,
            "static_measured": len(ratios),
            "future_pass": len(passed), "future_valid": len(valid),
            "future_pass_at_20": len(passed) / len(valid) if valid else None,
            "turn_tax": median(cell["cost_over_ref41"]["steps"] for cell in paired),
            "token_tax": median(cell["cost_over_ref41"]["total_tokens"] for cell in paired),
            "paired": len(paired),
        }
        rows.append(row)
        detail[builder] = row

    own = [cell for cell in cells if cell["builder_base"] == REFERENCE]
    valid = [cell for cell in own if cell["outcome"] in ("pass", "fail")]
    reference_row = {
        "builder": REFERENCE,
        "r41_pass": None, "r41_total": None,
        "static_mean": 1.0, "static_measured": None,
        "future_pass": sum(cell["outcome"] == "pass" for cell in valid),
        "future_valid": len(valid),
        "future_pass_at_20": (sum(cell["outcome"] == "pass" for cell in valid) / len(valid)) if valid else None,
        "turn_tax": 1.0, "token_tax": 1.0, "paired": len(valid),
    }
    rows.append(reference_row)

    lines = [
        "| Builder | R41 Pass | Mean R41 `B/Bref41` | Future Pass@20 | Turn Tax | Token Tax |",
        "|---|---:|---:|---:|---:|---:|",
    ]
    for row in rows:
        name = "Canonical `ref41` control" if row["builder"] == REFERENCE else row["builder"]
        r41 = ("—" if row["r41_pass"] is None or not row["r41_total"]
               else f'{row["r41_pass"]}/{row["r41_total"]} ({100 * row["r41_pass"] / row["r41_total"]:.1f}%)')
        static = ("—" if row["static_mean"] is None else f'{row["static_mean"]:.3f}')
        future = (f'{row["future_pass"]}/{row["future_valid"]} (—)'
                  if not row["future_valid"]
                  else f'{row["future_pass"]}/{row["future_valid"]} '
                       f'({100 * row["future_pass_at_20"]:.1f}%)')
        turn = f'{row["turn_tax"]:.2f}×' if row["turn_tax"] is not None else "—"
        token = f'{row["token_tax"]:.2f}×' if row["token_tax"] is not None else "—"
        lines.append(f"| {name} | {r41} | {static} | {future} | {turn} | {token} |")
    markdown = "\n".join(lines) + "\n"

    result = {"schema_version": "spaghetticodebench.v7.model_metrics.v1",
              "run_dir": str(run_dir),
              "max_agent_steps": analysis.get("max_agent_steps"),
              "maintainers": protocol.get("maintainer_models"),
              "rows": {row["builder"]: row for row in rows},
              "markdown": markdown}
    print(json.dumps(result["rows"], indent=2))
    print(markdown)
    if args.json:
        args.json.write_text(json.dumps(result, indent=2) + "\n")
    if args.markdown:
        args.markdown.write_text(markdown)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
