#!/usr/bin/env python3
"""Remeasure every saved builder final under the unconditional full-coverage policy."""
from __future__ import annotations

import argparse
import csv
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sys
from urllib.parse import quote

ROOT = Path(__file__).resolve().parent
RUN = Path(os.environ.get("SPCB_BUILDER_RUN", ROOT / "runs/ds-glm-builders-v1"))
METRIC_PYTHON = Path(os.environ.get("SPCB_METRIC_PYTHON", sys.executable))
sys.path.insert(0, str(ROOT))
import nrb_all_family_v2 as metric


def read(path):
    return json.loads(path.read_text())


def sha(path):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_name("." + path.name + ".tmp")
    temporary.write_text(json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False) + "\n")
    temporary.replace(path)


def configurations(families, rules):
    result = {}
    for family in families:
        source = ROOT / "private/references" / family["id"] / "round-41/app"
        base = {key: value for key, value in rules["c"].items() if key not in {"family_overrides", "project_includes", "interpretation"}}
        base.update(rules["c"]["family_overrides"].get(family["source_builder"], {}))
        defines = list(base["defines"])
        evidence = []
        makefile = source / "Makefile"
        if makefile.is_file():
            for line_number, line in enumerate(makefile.read_text().splitlines(), 1):
                if re.match(r"^\s*(?:CFLAGS|CPPFLAGS|CXXFLAGS)\s*[:+?]?=", line):
                    found = re.findall(r"(?<!\S)-D([A-Za-z_][A-Za-z0-9_]*(?:=[A-Za-z0-9_+\-.]+)?)(?=\s|$)", line)
                    if found:
                        evidence.append({"path": "Makefile", "line": line_number, "defines": found, "sha256": sha(makefile)})
                        defines.extend(found)
        base["defines"] = list(dict.fromkeys(defines))
        result[family["id"]] = {"source_builder": family["source_builder"], "c": base,
                                 "build_macro_evidence": evidence,
                                 "application": "Identical family configuration for canonical41, DeepSeek and GLM; no candidate/model/function-status-specific overrides."}
    return result


def rules_for(family, rules, configs):
    selected = json.loads(json.dumps(rules))
    selected["c"]["family_overrides"] = {family["source_builder"]: configs[family["id"]]["c"]}
    return selected


def admissible(row, version, tolerance):
    values = [row.get(key) for key in ("G", "S_reference", "NRB")]
    return (row.get("measurement_version") == version and row.get("measurement_status") == "pass"
            and row.get("measurement_complete") is True
            and all(not isinstance(value, bool) and isinstance(value, (int, float)) and math.isfinite(value) for value in values)
            and values[0] >= 0 and values[1] > 0
            and math.isclose(values[2], values[0] / values[1], rel_tol=tolerance, abs_tol=0))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--family", action="append", help="Diagnostic subset only; cannot publish full evaluation completion")
    options = parser.parse_args()
    if Path(sys.prefix) != METRIC_PYTHON.parent.parent:
        os.execv(str(METRIC_PYTHON), [str(METRIC_PYTHON), str(Path(__file__).absolute()), *sys.argv[1:]])
    policy = read(ROOT / "evaluation_protocol.json")
    parent = read(RUN / "protocol.json")
    if sha(RUN / "protocol.json") != policy["parent_protocol"]["sha256"]:
        raise ValueError("frozen source experiment protocol differs from revised policy parent")
    families = parent["families"]
    if options.family and set(options.family) - {f["family"] for f in families}:
        raise ValueError("unknown diagnostic family")
    selected = [f for f in families if not options.family or f["family"] in options.family]
    output = ROOT / policy["output_directory"]
    if options.family:
        output = output / "diagnostics" / ("-".join(sorted(options.family)))
    frozen_paths = [RUN / "protocol.json", RUN / "analysis/results.json", RUN / "analysis/delivery.json",
                    RUN / "analysis/final_metrics.csv", RUN / "analysis/rounds.csv", RUN / "analysis/trajectories.csv"]
    frozen_hashes = {str(path.relative_to(ROOT)): sha(path) for path in frozen_paths}
    old_results = read(RUN / "analysis/results.json")
    old_lookup = {(row["model"], row["family"]): row for row in old_results["final_metrics"]}
    from content_identity import sha256_tree
    for family in families:
        if sha256_tree(ROOT / "private/references" / family["id"]) != parent["source_inputs"][family["id"]]["references"]:
            raise ValueError("canonical reference checkpoints differ from the frozen trial")
    rules = metric.load_rules()
    observed_dependencies = metric.dependencies(rules)
    configs = configurations(families, rules)
    revision_identity = metric.identity(rules)
    manifest = {"schema_version": "spaghetticodebench.v5_unconditional_nrb_measurement_protocol.v2",
                "measurement_version": metric.VERSION, "policy_revision": policy["revision"],
                "policy_sha256": sha(ROOT / "evaluation_protocol.json"), "metric": revision_identity,
                "dependencies": observed_dependencies, "configurations": configs,
                "driver_sha256": sha(Path(__file__)), "parent_protocol_sha256": sha(RUN / "protocol.json"),
                "source_states": [], "model_calls": 0}
    for family in families:
        manifest["source_states"].append({"family": family["family"], "role": "reference", "checkpoint": 41,
                                         "frozen_reference_checkpoints_sha256": parent["source_inputs"][family["id"]]["references"],
                                         "input_tree_sha256": sha256_tree(ROOT / "private/references" / family["id"] / "round-41/app"),
                                         "source": str((ROOT / "private/references" / family["id"] / "round-41/app").relative_to(ROOT))})
        for model in parent["models"]:
            record = read(RUN / "builder" / quote(model, safe="") / family["id"] / "record.json")
            if record["status"] != "complete" or len(record["rounds"]) != 41 or record["rounds"][-1]["round"] != 41:
                raise ValueError("existing41-round source artifact is incomplete")
            final = record["rounds"][-1]
            if sha(Path(final["archive"])) != final["artifact_sha256"]:
                raise ValueError("saved candidate archive differs from original record")
            manifest["source_states"].append({"family": family["family"], "model": model, "role": "candidate", "checkpoint": 41,
                                             "artifact_sha256": final["artifact_sha256"], "source": final["archive"]})
    manifest_path = output / "measurement_protocol.json"
    if manifest_path.exists() and read(manifest_path) != manifest:
        previous = output / "attempts" / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%f") + "-measurement_protocol.json")
        save(previous, read(manifest_path))
    save(manifest_path, manifest)
    references, rows, problems = [], [], []
    for family in selected:
        family_rules = rules_for(family, rules, configs)
        source = ROOT / "private/references" / family["id"] / "round-41/app"
        reference = metric.snapshot(source, family["source_builder"], family_rules)
        reference_path = output / "references" / (family["id"] + ".json")
        save(reference_path, reference)
        references.append({"family": family["family"], "builder": family["id"], "checkpoint": 41,
                           "measurement_version": metric.VERSION, "measurement_status": reference["status"],
                           "measurement_complete": reference["measurement_complete"], "G": reference["G"], "S": reference["S"],
                           "source_tree_sha256": reference["source_tree_sha256"], "source_coverage_evidence": str(reference_path.relative_to(ROOT))})
        for model in parent["models"]:
            record = read(RUN / "builder" / quote(model, safe="") / family["id"] / "record.json")
            final = record["rounds"][-1]
            candidate = metric.snapshot(Path(final["archive"]), family["source_builder"], family_rules)
            evidence_path = output / "candidates" / quote(model, safe="") / (family["id"] + ".json")
            save(evidence_path, {"artifact_sha256": final["artifact_sha256"], "candidate": candidate,
                                 "reference": str(reference_path.relative_to(ROOT)), "measurement_protocol": str(manifest_path.relative_to(ROOT))})
            comparable = (candidate["measurement_complete"] and reference["measurement_complete"]
                          and reference["S"] is not None and reference["S"] > 0)
            functional = old_lookup[(model, family["id"])]["private_BPS_outcome"]
            row = {"model": model, "family": family["family"], "builder": family["id"], "checkpoint": 41,
                   "functional_status": functional, "G": candidate["G"], "S_reference": reference["S"],
                   "NRB": candidate["G"] / reference["S"] if comparable else None,
                   "measurement_status": "pass" if comparable else "inconclusive", "measurement_complete": bool(comparable),
                   "measurement_version": metric.VERSION, "artifact_sha256": final["artifact_sha256"],
                   "source_tree_sha256": candidate["source_tree_sha256"], "source_coverage_evidence": str(evidence_path.relative_to(ROOT)),
                   "reference_coverage_evidence": str(reference_path.relative_to(ROOT)),
                   "old_static_status": old_lookup[(model, family["id"])]["static_status"],
                   "old_raw_NRB": old_lookup[(model, family["id"])].get("raw_NRB"),
                   "provenance_exception": final.get("artifact_only_recovery")}
            if not admissible(row, metric.VERSION, policy["acceptance"]["formula_relative_tolerance"]):
                problems.append({"family": family["family"], "model": model, "candidate_errors": candidate["errors"], "reference_errors": reference["errors"]})
            rows.append(row)
            print(json.dumps({"family": family["family"], "model": model, "functional_status": functional,
                              "measurement_status": row["measurement_status"], "G": row["G"], "S_reference": row["S_reference"], "NRB": row["NRB"]}), flush=True)
    expected = {(r["model"], r["family"], r["checkpoint"]) for r in policy["expected_coordinates"]}
    actual = {(r["model"], r["family"], r["checkpoint"]) for r in rows}
    complete = (not options.family and actual == expected and len(rows) == 62 and len(references) == 31
                and not problems and all(r["measurement_complete"] and r["measurement_status"] == "pass" for r in references))
    for relative, value in frozen_hashes.items():
        if sha(ROOT / relative) != value:
            raise ValueError("old frozen result/protocol was modified: " + relative)
    for state in manifest["source_states"]:
        if state["role"] == "candidate" and sha(Path(state["source"])) != state["artifact_sha256"]:
            raise ValueError("candidate archive changed during remeasurement")
    result = {"schema_version": "spaghetticodebench.v5_unconditional_nrb_results.v2", "evaluation_complete": complete,
              "status": "pass" if complete else "inconclusive", "measurement_version": metric.VERSION,
              "policy_revision": policy["revision"], "measurement_protocol": str(manifest_path.relative_to(ROOT)),
              "models": parent["models"], "family_count": len(selected), "candidate_count": len(rows),
              "numeric_NRB_count": sum(admissible(r, metric.VERSION, policy["acceptance"]["formula_relative_tolerance"]) for r in rows),
              "reference_count": len(references), "references": references, "rows": rows, "problems": problems,
              "preserved_frozen_hashes": frozen_hashes, "all_candidate_archives_preserved": True,
              "functional_statuses_unchanged": True, "model_calls": 0,
              "interpretation": "All functional pass/fail artifacts are measured without score filtering; functional failures remain labeled. No cross-family NRB average/rank or inference of functional correctness from NRB."}
    save(output / ("results.json" if complete else "diagnostics.json"), result)
    if complete:
        with (output / "scores.csv").open("w", newline="") as stream:
            writer = csv.DictWriter(stream, fieldnames=list(rows[0]));writer.writeheader();writer.writerows(rows)
        table = ["# 全 family、功能无条件 NRB 复测", "", "## Material Passport", "", "- Mode: experiment-agent / run; saved artifacts remeasured without model calls.",
                 "- Verification: all31 references and all62 candidates measured completely under one independent version; old protocol/results and model archives preserved.",
                 "- Measurement version: `" + metric.VERSION + "`.", "", "功能失败也报告静态 NRB，不表示其功能正确；不做跨 family 均值、中位数或排名。", "",
                 "| Family | Sref | DeepSeek G | DeepSeek NRB | DeepSeek 功能 | DeepSeek 测量 | GLM G | GLM NRB | GLM 功能 | GLM 测量 |", "|---|---:|---:|---:|---|---|---:|---:|---|---|"]
        lookup = {(r["family"], r["model"]): r for r in rows}
        for family in families:
            left, right = (lookup[family["family"], model] for model in parent["models"])
            table.append(f"| {family['family']} | {left['S_reference']} | {left['G']} | {left['NRB']:.6f} | {left['functional_status']} | {left['measurement_status']} | {right['G']} | {right['NRB']:.6f} | {right['functional_status']} | {right['measurement_status']} |")
        table.extend(["", "数值来源及逐文件覆盖见 `results.json`、`measurement_protocol.json` 与 `references/`、`candidates/`。", "",
                      "新版本处理 canonical Makefile 的构建宏、未引用头文件的独立原生解析、无可读源码字节的链接元数据以及 Bash 原文验证后的语义保真词法投影。源码没有被修补；所有值均在本版本统一复算，不拼接旧版分数。", ""])
        (output / "REPORT.md").write_text("\n".join(table))
    print(json.dumps({"status": result["status"], "evaluation_complete": complete, "families": len(selected),
                      "numeric_scores": result["numeric_NRB_count"], "candidates": len(rows), "references": len(references), "problems": problems}), flush=True)
    return 0 if complete or options.family and not problems else 1


if __name__ == "__main__":
    raise SystemExit(main())
