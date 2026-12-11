"""Native C NRB v2 with explicit coverage of every selected source file.

Parse all selected C translation units first. Every selected header outside
their combined include closure is then parsed, unchanged, as a C header
translation unit. Clang owns preprocessing, including include guards and cyclic
includes. Function ownership and control/workload counts are the frozen native
C rules, not a second metric.
"""
from __future__ import annotations

from functools import lru_cache
import hashlib
from pathlib import Path

import nrb_c as frozen


VERSION = "nrb-configured-c-full-inventory-v2"
COVERAGE_POLICY = "all-c-then-unreached-headers-native-c-header-v2"


def measure(state: Path, source_paths: list[str], config: dict) -> dict:
    state = state.resolve()
    includes = [Path(p).resolve() for p in config["external_includes"]]
    if any(not p.is_dir() for p in includes):
        raise ValueError("configured C analysis include directory is absent")
    runtime = frozen.runtime_identity()
    if runtime["version"] != config["runtime_version"]:
        raise ValueError("loaded native libclang differs from declared C runtime")

    @lru_cache(maxsize=4096)
    def canonical(path):
        return Path(path).resolve()

    def label(path):
        path = canonical(str(path))
        if path.is_relative_to(state):
            return "{state}/" + path.relative_to(state).as_posix()
        for number, root in enumerate(includes):
            if path.is_relative_to(root):
                return f"{{include:{number}}}/" + path.relative_to(root).as_posix()
        return "{outside}/" + path.name

    selected = {canonical(str(state / p)): p for p in source_paths}
    project_dirs = sorted({str((state / p).parent) for p in source_paths})
    common_args = ["-std=" + config["standard"], "-nostdinc",
                   *["-D" + d for d in config["defines"]],
                   *sum((["-I", p] for p in project_dirs), []),
                   *sum((["-I", str(p)] for p in includes), [])]
    compiler_args = ["-x", "c", *common_args]
    binary_kind, logical_kinds = frozen._operators()
    cx = frozen.cx
    index = cx.Index.create()
    units, errors, seen = [], [], {}
    parses, covered_headers, external_headers = {}, set(), {}
    coverage = {}
    for relative in source_paths:
        with (state / relative).open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        coverage[relative] = {"path": relative, "sha256": digest,
                              "kind": None, "translation_units": []}

    def parse(relative, header=False):
        args = ["-x", "c-header" if header else "c", *common_args]
        coverage[relative]["kind"] = "standalone-header" if header else "translation-unit"
        reached = {relative}
        result = {"path": relative, "status": "inconclusive", "functions": 0,
                  "diagnostics": [], "compiler_args": args,
                  "coverage": coverage[relative]["kind"]}
        parses[relative] = result
        try:
            tu = index.parse(str(state / relative), args=args,
                             options=cx.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
        except cx.TranslationUnitLoadError as exc:
            error = {"kind": "clang-translation-unit-load-error",
                     "message": str(exc).replace(str(state), "{state}")}
            result["errors"] = [error]
            errors.append({"path": relative, **error})
            coverage[relative]["translation_units"].append(relative)
            return

        scope_errors = []
        for inclusion in tu.get_includes():
            if inclusion.include is None:
                continue
            included = canonical(inclusion.include.name)
            if included in selected:
                path = selected[included]
                reached.add(path)
                if Path(path).suffix.lower() != ".c":
                    covered_headers.add(path)
            elif included.is_relative_to(state):
                scope_errors.append({"kind": "included-project-source-outside-selected-inventory",
                                     "path": included.relative_to(state).as_posix()})
            elif any(included.is_relative_to(root) for root in includes):
                stat = included.stat()
                external_headers[label(included)] = frozen._external_header_hash(
                    str(included), stat.st_size, stat.st_mtime_ns)
            else:
                scope_errors.append({"kind": "include-outside-declared-analysis-roots",
                                     "path": included.name})
        for path in sorted(reached):
            coverage[path]["translation_units"].append(relative)
        if scope_errors:
            # Preserve the frozen boundary: never serialize diagnostic tokens
            # from an include outside the declared roots, or count its AST.
            result["errors"] = scope_errors
            errors.extend({"translation_unit": relative, **e} for e in scope_errors)
            return

        diagnostics = [{"severity": d.severity,
                        "message": d.spelling.replace(str(state), "{state}"),
                        "location": {"path": label(d.location.file.name) if d.location.file else None,
                                     "line": d.location.line, "column": d.location.column}}
                       for d in tu.diagnostics]
        result["diagnostics"] = diagnostics
        fatal = [d for d in diagnostics if d["severity"] >= cx.Diagnostic.Error]
        if fatal:
            errors.extend({"path": relative, "kind": "clang-diagnostic", **d} for d in fatal)
            return

        local_errors = []
        for cursor in tu.cursor.get_children():
            if (cursor.kind != cx.CursorKind.FUNCTION_DECL or not cursor.is_definition()
                    or not cursor.location.file):
                continue
            path = selected.get(canonical(cursor.location.file.name))
            if path is None:
                continue
            unit = frozen._function(cursor, path, binary_kind, logical_kinds)
            key = (path, unit["start_byte"], unit["end_byte"], unit["name"])
            if key in seen:
                if (seen[key]["G"], seen[key]["S"]) != (unit["G"], unit["S"]):
                    local_errors.append({"path": path, "kind": "header-configuration-disagreement"})
                continue
            seen[key] = unit
            units.append(unit)
            local_errors.extend({"path": path, **e} for e in unit["errors"])
            result["functions"] += 1
        errors.extend(local_errors)
        if local_errors:
            result["errors"] = local_errors
        else:
            result["status"] = "pass"

    translation_units = [p for p in source_paths if Path(p).suffix.lower() == ".c"]
    for relative in translation_units:
        parse(relative)
    standalone_headers = sorted(p for p in source_paths
                                if Path(p).suffix.lower() != ".c" and p not in covered_headers)
    for relative in standalone_headers:
        parse(relative, header=True)

    if not source_paths:
        errors.append({"kind": "no-selected-c-sources"})
    failed_owners = {e["path"] for e in errors if "path" in e}
    for relative, item in coverage.items():
        if item["kind"] is None:
            item["kind"] = "covered-header"
        item["status"] = ("pass" if relative not in failed_owners and any(
            parses[root]["status"] == "pass" for root in item["translation_units"])
            else "inconclusive")
    missing = [p for p, item in coverage.items() if not item["translation_units"]]
    if missing:
        errors.append({"kind": "selected-source-without-native-coverage", "paths": sorted(missing)})

    owned_counts = {}
    for unit in units:
        owned_counts[unit["path"]] = owned_counts.get(unit["path"], 0) + 1
    files = []
    for relative in source_paths:
        item = coverage[relative]
        if relative in parses:
            record = {**parses[relative], "sha256": item["sha256"]}
        else:
            record = {"path": relative, "status": item["status"],
                      "functions": owned_counts.get(relative, 0),
                      "coverage": "covered-header", "sha256": item["sha256"]}
        record["translation_units"] = item["translation_units"]
        files.append(record)

    return {"language": "c", "version": VERSION, "config": config,
            "compiler_args": compiler_args, "runtime": runtime,
            "effective_include_roots": ["{state}/" + Path(p).relative_to(state).as_posix()
                                        for p in project_dirs] + [str(p) for p in includes],
            "external_headers": external_headers, "files": files, "units": units,
            "errors": errors,
            "coverage": {"policy": COVERAGE_POLICY, "complete": bool(source_paths) and not errors,
                         "selected_files": len(source_paths), "files": list(coverage.values())},
            "adaptations": [{"kind": "native-standalone-header", "path": p,
                             "language": "c-header"}
                            for p, item in coverage.items() if item["kind"] == "standalone-header"],
            "G": sum(u["G"] for u in units) if not errors else None,
            "S": sum(u["S"] for u in units) if not errors else None,
            "status": "pass" if not errors else "inconclusive"}
