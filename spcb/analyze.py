#!/usr/bin/env python3
"""Score a hard-budget future run from its declared cells and saved records."""
from __future__ import annotations

import argparse
import csv
import json
import statistics
from collections import Counter, defaultdict
from pathlib import Path
from urllib.parse import quote

from run_futures import ROOT, REFERENCE, read, save


def _ranks(values):
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = [0.0] * len(values)
    i = 0
    while i < len(order):
        j = i
        while j + 1 < len(order) and values[order[j + 1]] == values[order[i]]:
            j += 1
        for k in range(i, j + 1):
            out[order[k]] = (i + j) / 2
        i = j + 1
    return out


def spearman(x, y):
    """Spearman rank correlation; None when a side has no variation."""
    if len(x) < 3 or len(set(x)) < 2 or len(set(y)) < 2:
        return None
    rx, ry = _ranks(x), _ranks(y)
    mx, my = statistics.fmean(rx), statistics.fmean(ry)
    num = sum((a - mx) * (b - my) for a, b in zip(rx, ry))
    den = (sum((a - mx) ** 2 for a in rx) * sum((b - my) ** 2 for b in ry)) ** 0.5
    return num / den if den else None

SCORES = ("static", "static/gpt-core20")
METRICS = ("steps", "tool_calls", "prompt_tokens", "completion_tokens", "total_tokens")


def static_ratios():
    scores = {}
    for panel in SCORES:
        with (ROOT / "evidence" / panel / "scores.csv").open(newline="") as stream:
            for row in csv.DictReader(stream):
                if row["status"] == "pass" and row["ratio"]:
                    scores[row["family"], row["model"], row["artifact_sha256"]] = float(row["ratio"])
    for path in sorted((ROOT / "evidence/static-extra").glob("*/scores.json")):
        for row in json.loads(path.read_text()).get("repositories", []):
            if row.get("status") == "pass" and row.get("ratio"):
                scores[row["family"], row["model"], row["artifact_sha256"]] = float(row["ratio"])
    return scores


def load_rows(run_dir, protocol, reference_run=None):
    ratios = static_ratios()
    for task in protocol["tasks"]:
        family, future = task["family"], task["future"]
        builder, model = task["builder_model"], task["model"]
        source = run_dir
        if builder == REFERENCE and reference_run is not None:
            source = reference_run
        path = (source / "futures" / "ref41" / quote(model, safe="")
                / family / f"future-{future}" / "record.json") if builder == REFERENCE else (
               run_dir / "futures" / quote(builder, safe="") / quote(model, safe="")
               / family / f"future-{future}" / "record.json")
        record = read(path) if path.is_file() else {}
        test = record.get("test") or {}
        completed = record.get("status") == "complete" and test.get("status") in {"pass", "fail"}
        zero_reason = "failed_base_zero"
        declared_zero = task.get("builder_zero") == zero_reason
        recorded_zero = record.get("imputed") == zero_reason
        imputed = {}
        if recorded_zero or (declared_zero and completed):
            if not (declared_zero and recorded_zero and completed
                    and test["status"] == "fail" and builder != REFERENCE):
                raise ValueError(f"invalid failed-base zero: {path}")
            imputed["imputed"] = zero_reason
        agent = {} if imputed else record.get("agent_cost") or {}
        usage = agent.get("usage") or {}
        if completed and not imputed:
            steps = agent.get("steps")
            if type(steps) is not int or not 0 <= steps <= protocol["max_agent_steps"]:
                raise ValueError(f"completed cell lacks valid hard-budget usage: {path}")
        yield {"family": family, "future": future, "builder_model": builder, "maintainer": model,
               "builder_base": task["builder_base"], "builder_sha256": task["builder_artifact_sha256"],
               "B_ratio": ratios.get((family, builder, task["builder_artifact_sha256"])),
               "outcome": test["status"] if completed else "missing",
               "agent_status": record.get("agent_status"),
               "cost": {name: (agent if name in METRICS[:2] else usage).get(name) for name in METRICS},
               **imputed}


def median_metrics(rows, key):
    metrics = {}
    for name in METRICS:
        values = [row[key][name] for row in rows if row[key].get(name) is not None]
        metrics[name] = {"n": len(values), "median": statistics.median(values) if values else None}
    return metrics


def summary(rows):
    outcomes = Counter(row["outcome"] for row in rows)
    valid = outcomes["pass"] + outcomes["fail"]
    passed = [row for row in rows if row["outcome"] == "pass"]
    return {
        "scheduled": len(rows), "valid": valid, "missing": outcomes["missing"],
        "pass": outcomes["pass"], "fail": outcomes["fail"],
        "pass_at_budget": outcomes["pass"] / valid if valid else None,
        "stop_reasons_on_valid_cells": dict(Counter(
            row.get("imputed") or row["agent_status"] for row in rows
            if row["outcome"] != "missing")),
        "median_successful_cost": median_metrics(passed, "cost"),
        "median_successful_cost_over_ref41": median_metrics(passed, "cost_over_ref41"),
    }


def discrimination(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row["family"], row["future"]].append(row["outcome"])
    observed, complete = Counter(), Counter()
    for values in groups.values():
        valid = [value for value in values if value != "missing"]
        kind = ("not_comparable" if len(valid) < 2 else "varying" if len(set(valid)) > 1
                else "all_pass" if valid[0] == "pass" else "all_fail")
        observed[kind] += 1
        if len(valid) == len(values) and len(valid) >= 2:
            complete[kind] += 1

    def details(counts):
        comparable = sum(counts[k] for k in ("varying", "all_pass", "all_fail"))
        return {"counts": dict(counts), "comparable": comparable,
                "varying_rate": counts["varying"] / comparable if comparable else None}

    return {"observed": details(observed), "all_declared_bases_observed": details(complete)}


def correlations(rows):
    results = {}
    for name in ("pass_at_budget", *METRICS):
        groups = defaultdict(list)
        for row in rows:
            ratio = row["B_ratio"]
            if ratio is None or row["outcome"] == "missing":
                continue
            y = (int(row["outcome"] == "pass") if name == "pass_at_budget" else
                 row["cost"][name] if row["outcome"] == "pass" else None)
            if y is not None:
                groups[row["family"], row["future"]].append((ratio, y))
        xs, ys = [], []
        comparable = [group for group in groups.values() if len(group) >= 2]
        for group in comparable:
            xcenter = statistics.fmean(x for x, _ in group)
            ycenter = statistics.fmean(y for _, y in group)
            xs.extend(x - xcenter for x, _ in group)
            ys.extend(y - ycenter for _, y in group)
        results[name] = {"rho": spearman(xs, ys), "paired_tasks": len(comparable), "cells": len(xs)}
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run_dir", type=Path)
    parser.add_argument("--reference-run", type=Path,
                        help="read ref41 cells from a shared reference run")
    args = parser.parse_args()
    run_dir = args.run_dir.resolve()
    reference_run = args.reference_run.resolve() if args.reference_run else None
    protocol = read(run_dir / "future-protocol.json")
    if "max_agent_steps" not in protocol:
        parser.error("the run must declare a hard assistant-turn budget")
    rows = list(load_rows(run_dir, protocol, reference_run))
    controls = {(row["family"], row["future"], row["maintainer"]): row for row in rows
                if row["builder_base"] == REFERENCE and row["outcome"] == "pass"}
    for row in rows:
        ratios = {}
        baseline = controls.get((row["family"], row["future"], row["maintainer"]))
        if baseline and row["builder_base"] != REFERENCE and row["outcome"] == "pass":
            for name, observed in row["cost"].items():
                reference = baseline["cost"][name]
                if observed is not None and reference and (observed > 0 or name == "tool_calls"):
                    ratios[name] = observed / reference
        row["cost_over_ref41"] = ratios
    models = {}
    for model in protocol["maintainer_models"]:
        observed = [row for row in rows if row["maintainer"] == model]
        candidates = [row for row in observed if row["builder_base"] != REFERENCE]
        models[model] = {
            "builders": summary(candidates),
            "ref41": summary([row for row in observed if row["builder_base"] == REFERENCE]),
            "by_builder": {builder: summary([row for row in candidates if row["builder_model"] == builder])
                           for builder in sorted({row["builder_model"] for row in candidates})},
            "discrimination": discrimination(candidates),
            "within_task_spearman_exact_static_snapshot": correlations(candidates),
        }
    result = {"schema_version": "spaghetticodebench.v7.budgeted_future_analysis.v1",
              "max_agent_steps": protocol["max_agent_steps"], "by_maintainer": models, "cells": rows}
    save(run_dir / "budgeted-analysis.json", result)
    print(json.dumps({"max_agent_steps": protocol["max_agent_steps"], "by_maintainer": models}, indent=2))


if __name__ == "__main__":
    main()
