"""Configured C control/workload AST projection; target code is never executed.

Uses libclang operators (including macro expansions), not token-string guesses.
Headers are owned once across TUs; external/system definitions never contribute.
"""
from __future__ import annotations

import ctypes
from functools import lru_cache
import hashlib
from pathlib import Path

import clang.cindex as cx

VERSION = "nrb-configured-c-owned-control-v1"


@lru_cache(maxsize=1)
def runtime_identity():
    version = cx.conf.lib.clang_getClangVersion
    version.argtypes, version.restype = [], cx._CXString
    observed = cx.conf.lib.clang_getCString(version())
    library = Path(cx.conf.lib._name)
    with library.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"version": observed, "library": library.name, "library_sha256": digest}


@lru_cache(maxsize=4096)
def _external_header_hash(path, size, mtime_ns):
    with Path(path).open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def _operators():
    kind = cx.conf.lib.clang_getCursorBinaryOperatorKind
    kind.argtypes, kind.restype = [cx.Cursor], ctypes.c_int
    spelling = cx.conf.lib.clang_getBinaryOperatorKindSpelling
    spelling.argtypes, spelling.restype = [ctypes.c_int], cx._CXString
    logical = {}
    for number in range(1, 34):
        value = cx.conf.lib.clang_getCString(spelling(number))
        if value in ("&&", "||"):
            logical[number] = value
    if set(logical.values()) != {"&&", "||"}:
        raise ValueError("libclang binary operator API is unavailable")
    return kind, logical


def _function(cursor, relative, binary_kind, logical_kinds):
    events, errors = [], []
    statements = 0
    controls = {"IF_STMT", "FOR_STMT", "WHILE_STMT", "DO_STMT", "SWITCH_STMT"}
    leaves = {"RETURN_STMT", "BREAK_STMT", "CONTINUE_STMT", "GOTO_STMT", "INDIRECT_GOTO_STMT",
              "ASM_STMT", "GCC_ASM_STMT", "MS_ASM_STMT"}

    def position(node):
        return {"line": node.location.line, "column": node.location.column,
                "start_byte": node.extent.start.offset, "end_byte": node.extent.end.offset}

    def add(node, rule, increment, nesting):
        events.append({"rule": rule, "increment": increment, "nesting": nesting, **position(node)})

    def control(node, nesting, is_elif=False, suppress_logical=False):
        kind = node.kind.name
        children = list(node.get_children())
        if kind == "IF_STMT":
            add(node, "elif" if is_elif else "if", 1 if is_elif else 1 + nesting, nesting)
            if len(children) < 2:
                errors.append({"kind": "missing-if-body", **position(node)})
                return
            control(children[0], nesting)
            control(children[1], nesting + 1)
            if len(children) > 2:
                alternative = children[2]
                if alternative.kind.name == "IF_STMT":
                    control(alternative, nesting, True)
                else:
                    add(alternative, "else", 1, nesting)
                    control(alternative, nesting + 1)
        elif kind in {"FOR_STMT", "WHILE_STMT", "DO_STMT", "SWITCH_STMT"}:
            add(node, kind.lower(), 1 + nesting, nesting)
            body = children[0] if kind == "DO_STMT" else children[-1] if children else None
            for child in children:
                control(child, nesting + int(child == body))
        elif kind == "CONDITIONAL_OPERATOR":
            add(node, "conditional", 1 + nesting, nesting)
            for index, child in enumerate(children):
                control(child, nesting + int(index > 0))
        elif kind == "BINARY_OPERATOR":
            opcode = binary_kind(node)
            if opcode <= 0:
                errors.append({"kind": "unresolved-binary-operator", **position(node)})
            operator = logical_kinds.get(opcode)
            if operator and not suppress_logical:
                sequence = []

                def flatten(current):
                    nested = list(current.get_children())
                    if current.kind.name == "BINARY_OPERATOR" and binary_kind(current) in logical_kinds and len(nested) == 2:
                        flatten(nested[0])
                        sequence.append((current, logical_kinds[binary_kind(current)]))
                        flatten(nested[1])

                flatten(node)
                previous = None
                for item, op in sequence:
                    if op != previous:
                        add(item, "logical-run:" + op, 1, nesting)
                    previous = op
            for child in children:
                child_logical = child.kind.name == "BINARY_OPERATOR" and binary_kind(child) in logical_kinds
                control(child, nesting, suppress_logical=bool(operator and child_logical))
        else:
            for child in children:
                control(child, nesting)

    def workload(node):
        nonlocal statements
        kind = node.kind.name
        children = list(node.get_children())
        if kind in {"COMPOUND_STMT", "UNEXPOSED_STMT", "UNEXPOSED_EXPR"}:
            for child in children:
                workload(child)
            return
        if kind in {"LABEL_STMT", "CASE_STMT", "DEFAULT_STMT"}:
            if children:
                workload(children[-1])
            return
        if kind == "DECL_STMT":
            statements += int(any(c.kind.name == "VAR_DECL" and any(v.kind.is_expression() for v in c.get_children()) for c in children))
        elif kind in controls or kind in leaves or node.kind.is_expression():
            statements += 1
        elif kind not in {"NULL_STMT", "FUNCTION_DECL"}:
            errors.append({"kind": "unsupported-statement", "syntax": kind, **position(node)})
        if kind == "IF_STMT":
            for child in children[1:]:
                workload(child)
        elif kind in {"FOR_STMT", "WHILE_STMT", "SWITCH_STMT"} and children:
            workload(children[-1])
        elif kind == "DO_STMT" and children:
            workload(children[0])

    body = next((n for n in cursor.get_children() if n.kind.name == "COMPOUND_STMT"), None)
    if body is None:
        errors.append({"kind": "missing-function-body"})
    else:
        control(body, 0)
        workload(body)
    return {"path": relative, "name": cursor.spelling, "kind": "function", **position(cursor),
            "G": sum(e["increment"] for e in events) if not errors else None,
            "S": statements if not errors else None, "contributions": events, "errors": errors}


def measure(state: Path, source_paths: list[str], config: dict):
    standard = config["standard"]
    includes = [Path(p).resolve() for p in config["external_includes"]]
    if any(not p.is_dir() for p in includes):
        raise ValueError("configured C analysis include directory is absent")
    runtime = runtime_identity()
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
    args = ["-x", "c", "-std=" + standard, "-nostdinc", *["-D" + d for d in config["defines"]],
            *sum((["-I", p] for p in project_dirs), []),
            *sum((["-I", str(p)] for p in includes), [])]
    binary_kind, logical_kinds = _operators()
    index = cx.Index.create()
    files, units, errors, seen = [], [], [], {}
    covered_headers, external_headers = set(), {}
    translation_units = [p for p in source_paths if Path(p).suffix.lower() == ".c"]
    for relative in translation_units:
        tu = index.parse(str(state / relative), args=args,
                         options=cx.TranslationUnit.PARSE_DETAILED_PROCESSING_RECORD)
        scope_errors = []
        for inclusion in tu.get_includes():
            if inclusion.include is None:
                continue
            included = canonical(inclusion.include.name)
            if included in selected:
                covered_headers.add(selected[included])
            elif included.is_relative_to(state):
                scope_errors.append({"kind": "included-project-source-outside-selected-inventory",
                                     "path": included.relative_to(state).as_posix()})
            elif any(included.is_relative_to(root) for root in includes):
                stat = included.stat()
                external_headers[label(included)] = _external_header_hash(str(included), stat.st_size, stat.st_mtime_ns)
            else:
                scope_errors.append({"kind": "include-outside-declared-analysis-roots", "path": included.name})
        if scope_errors:
            # Do not serialize diagnostic tokens from an unapproved host include.
            errors.extend({"translation_unit": relative, **e} for e in scope_errors)
            files.append({"path": relative, "status": "inconclusive", "functions": 0,
                          "diagnostics": [], "errors": scope_errors})
            continue
        diagnostics = [{"severity": d.severity, "message": d.spelling.replace(str(state), "{state}"),
                        "location": {"path": label(d.location.file.name) if d.location.file else None,
                                     "line": d.location.line, "column": d.location.column}}
                       for d in tu.diagnostics]
        fatal = [d for d in diagnostics if d["severity"] >= cx.Diagnostic.Error]
        errors.extend({"path": relative, "kind": "clang-diagnostic", **d} for d in fatal)
        if fatal:
            files.append({"path": relative, "status": "inconclusive", "functions": 0,
                          "diagnostics": diagnostics})
            continue
        count = 0
        for cursor in tu.cursor.get_children():
            if cursor.kind != cx.CursorKind.FUNCTION_DECL or not cursor.is_definition() or not cursor.location.file:
                continue
            path = selected.get(canonical(cursor.location.file.name))
            if path is None:
                continue
            unit = _function(cursor, path, binary_kind, logical_kinds)
            key = (path, unit["start_byte"], unit["end_byte"], unit["name"])
            if key in seen:
                if (seen[key]["G"], seen[key]["S"]) != (unit["G"], unit["S"]):
                    errors.append({"path": path, "kind": "header-configuration-disagreement"})
                continue
            seen[key] = unit
            units.append(unit)
            errors.extend({"path": path, **e} for e in unit["errors"])
            count += 1
        files.append({"path": relative, "status": "pass" if not fatal else "inconclusive",
                      "functions": count, "diagnostics": diagnostics})
    missing = sorted(p for p in source_paths if Path(p).suffix.lower() != ".c" and p not in covered_headers)
    if missing:
        errors.append({"kind": "project-headers-outside-include-closure", "paths": missing})
    if not translation_units:
        errors.append({"kind": "no-c-translation-units"})
    return {"language": "c", "version": VERSION, "config": config, "compiler_args": args,
            "runtime": runtime, "effective_include_roots": ["{state}/" + Path(p).relative_to(state).as_posix() for p in project_dirs] + [str(p) for p in includes],
            "external_headers": external_headers, "files": files, "units": units, "errors": errors,
            "G": sum(u["G"] for u in units) if not errors else None,
            "S": sum(u["S"] for u in units) if not errors else None,
            "status": "pass" if not errors else "inconclusive"}
