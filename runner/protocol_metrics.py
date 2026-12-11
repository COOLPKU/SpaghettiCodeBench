"""Aggregate the declared builder roster and fixed maintainer panel."""
from __future__ import annotations

from collections import Counter
from statistics import mean
from typing import Any


def valid_cell(cell: dict[str, Any] | None) -> bool:
    if not cell:
        return False
    joint = cell.get("joint")
    if joint not in (0, 1):
        joint = (cell.get("verifier") or {}).get("joint_reward")
    return bool(cell.get("ok", cell.get("status") in {"pass", "fail"}) and joint in (0, 1))


def joint_value(cell: dict[str, Any]) -> int | None:
    joint = cell.get("joint")
    if joint not in (0, 1):
        joint = (cell.get("verifier") or {}).get("joint_reward")
    return joint if joint in (0, 1) else None


def metrics_report(
    roster: list[dict[str, Any]],
    builder_results: dict[str, dict[str, dict[str, Any]]],
    maintainer_cells: dict[tuple[str, str, str, str], dict[str, Any]],
    maintainer_models: list[str],
    branches: dict[str, list[str]],
    reference: dict[tuple[str, str], dict[str, Any]],
) -> dict[str, Any]:
    bps, matrix, fma, rf, detail = {}, {}, {}, {}, {}
    reference_branches = [branch for builder in roster for branch in branches[builder["task_id"]]]
    reference_panel = {}
    for maintainer in maintainer_models:
        observed = [reference.get((maintainer, branch)) for branch in reference_branches]
        valid = [cell for cell in observed if valid_cell(cell)]
        reference_panel[maintainer] = {
            "expected": len(reference_branches),
            "attempted": sum(cell is not None for cell in observed),
            "valid": len(valid),
            "passed": sum(joint_value(cell) == 1 for cell in valid),
            "invalid": sum(cell is not None and not valid_cell(cell) for cell in observed),
            "missing": sum(cell is None for cell in observed),
            "complete": len(valid) == len(reference_branches),
        }
    reference_coverage = {
        key: sum(row[key] for row in reference_panel.values())
        for key in ("expected", "attempted", "valid", "passed", "invalid", "missing")
    }
    reference_coverage.update(
        complete=bool(reference_panel) and all(row["complete"] for row in reference_panel.values()),
        per_maintainer=reference_panel,
    )
    for model, records in sorted(builder_results.items()):
        per_family = {
            b["task_id"]: records.get(b["task_id"], {}).get("status", "missing")
            for b in roster
        }
        counts = Counter(per_family.values())
        valid = counts["pass"] + counts["fail"]
        bps[model] = {
            "attempted": valid + counts["invalid"], "valid": valid,
            "passed": counts["pass"],
            "bps_rate": counts["pass"] / valid if valid else None,
            "no_image": counts["no_image"], "invalid": counts["invalid"],
            "missing": counts["missing"], "expected": len(roster),
            "complete": valid == len(roster), "per_family": per_family,
        }
        eligible = [g for g, status in per_family.items() if status == "pass"]
        expected = sum(len(branches[g]) for g in eligible)
        matrix[model], rf_panel = {}, {}
        for maintainer in maintainer_models:
            accuracies, ratios, family_detail = [], [], {}
            cells_done = invalid = paired = reference_done = missing_tokens = 0
            for family in eligible:
                outcomes, family_ratios = [], []
                for branch in branches[family]:
                    cell = maintainer_cells.get((model, maintainer, family, branch))
                    ref = reference.get((maintainer, branch))
                    reference_done += valid_cell(ref)
                    if not valid_cell(cell):
                        invalid += cell is not None
                        continue
                    outcome = joint_value(cell)
                    outcomes.append(outcome)
                    if outcome != 1 or not valid_cell(ref) or joint_value(ref) != 1:
                        continue
                    tokens_b = (cell.get("usage") or {}).get("total_tokens")
                    tokens_r = (ref.get("usage") or {}).get("total_tokens")
                    if not isinstance(tokens_b, (int, float)) or not isinstance(tokens_r, (int, float)) \
                            or tokens_b <= 0 or tokens_r <= 0:
                        missing_tokens += 1
                        continue
                    family_ratios.append(tokens_b / tokens_r)
                    paired += 1
                family_detail[family] = {
                    "pass": sum(outcomes), "cells": len(outcomes),
                    "expected": len(branches[family]),
                    "rate": mean(outcomes) if outcomes else None,
                }
                cells_done += len(outcomes)
                if outcomes:
                    accuracies.append(mean(outcomes))
                if family_ratios:
                    ratios.append(mean(family_ratios))
            matrix[model][maintainer] = {
                "family_macro": mean(accuracies) if accuracies else None,
                "families": len(accuracies), "cells": cells_done,
                "expected_cells": expected, "invalid": invalid,
                "missing": expected - cells_done - invalid,
                "complete": bps[model]["complete"] and cells_done == expected,
                "per_family": family_detail,
            }
            rf_panel[maintainer] = {
                "value": mean(ratios) if ratios else None,
                "paired_cells": paired, "families": len(ratios),
                "reference_valid_cells": reference_done,
                "missing_token_pairs": missing_tokens,
                "complete": matrix[model][maintainer]["complete"]
                and reference_done == expected and missing_tokens == 0,
            }
        columns = list(matrix[model].values())
        fma[model] = (
            mean(c["family_macro"] for c in columns)
            if columns and all(c["complete"] and c["family_macro"] is not None for c in columns)
            else None
        )
        paired = sum(c["paired_cells"] for c in rf_panel.values())
        rf_complete = bool(rf_panel) and all(c["complete"] for c in rf_panel.values())
        rf[model] = {
            "value": mean(c["value"] for c in rf_panel.values())
            if rf_complete and all(c["value"] is not None for c in rf_panel.values()) else None,
            "paired_cells": paired, "eligible_cells": expected * len(maintainer_models),
            "coverage": paired / (expected * len(maintainer_models))
            if expected and maintainer_models else None,
            "family_macro_cells": sum(c["families"] for c in rf_panel.values()),
            "complete": rf_complete, "per_maintainer": rf_panel,
        }
        detail[model] = {}
        for builder in roster:
            family = builder["task_id"]
            record = records.get(family, {})
            cells = [maintainer_cells.get((model, m, family, q))
                     for m in maintainer_models for q in branches[family]]
            outcomes = [joint_value(c) for c in cells if valid_cell(c)]
            detail[model][family] = {
                "status": per_family[family], "bps": per_family[family] == "pass",
                "rounds": len(builder.get("rounds", [])),
                "rounds_completed": record.get("rounds_completed"),
                "usage_total_tokens": (record.get("usage") or {}).get("total_tokens"),
                "repo_stats": record.get("repo_stats") or {},
                "cross_branch_pass": sum(outcomes), "cross_branch_cells": len(outcomes),
            }
    return {
        "bps": bps, "matrix": matrix, "fma": fma, "rf": rf, "detail": detail,
        "maintainer_panel": maintainer_models,
        "reference_coverage": reference_coverage,
        "complete": bool(bps) and bool(maintainer_models)
        and reference_coverage["complete"]
        and all(row["complete"] for row in bps.values())
        and all(c["complete"] for row in matrix.values() for c in row.values())
        and all(row["complete"] for row in rf.values()),
    }
