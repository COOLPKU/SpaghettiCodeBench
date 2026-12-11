"""Pinned native syntax parsers for Go, Bash and JavaScript; no target execution."""
from __future__ import annotations

import importlib
import time
from pathlib import Path

from tree_sitter import Language, Parser
from nrb_bash import file_units as bash_units, parse_with_radix_expansions, validator_identity
from nrb_javascript import _file_units as javascript_units

VERSION = "nrb-owned-native-syntax-v1"


def position(node):
    return {"line": node.start_point.row + 1, "column_utf8": node.start_point.column,
            "start_byte": node.start_byte, "end_byte": node.end_byte}


def go_units(root, source, path):
    result = []
    functions = {"function_declaration", "method_declaration", "func_literal"}
    dispatches = {"expression_switch_statement", "type_switch_statement", "select_statement"}
    clauses = {"expression_case", "type_case", "communication_case", "default_case"}
    statements = {"if_statement", "for_statement", *dispatches, "expression_statement",
                  "send_statement", "inc_statement", "dec_statement", "assignment_statement",
                  "short_var_declaration", "go_statement", "defer_statement", "return_statement",
                  "break_statement", "continue_statement", "goto_statement", "fallthrough_statement"}

    def unit(node, name, kind):
        row = {"path": path, "name": name, "kind": kind, **position(node),
               "G": 0, "S": 0, "contributions": [], "errors": []}
        result.append(row)
        return row

    module = unit(root, "<module>", "module")
    pending = [(root, module, 0, False, False)]

    def add(owner, node, rule, value, level):
        owner["G"] += value
        owner["contributions"].append({"rule": rule, "increment": value,
                                        "nesting": level, **position(node)})

    def logical(node):
        operator = node.child_by_field_name("operator")
        return node.type == "binary_expression" and operator is not None and operator.type in {"&&", "||"}

    while pending:
        node, owner, nesting, is_elif, in_header = pending.pop()
        kind = node.type
        if kind in functions:
            name = node.child_by_field_name("name")
            body = node.child_by_field_name("body")
            inner = unit(node, name.text.decode() if name else "<closure>", kind)
            if body is not None:
                pending.append((body, inner, 0, False, False))
            continue
        if not in_header:
            if kind in statements:
                owner["S"] += 1
            elif kind == "var_declaration":
                specs = [c for c in node.named_children if c.type == "var_spec"]
                for child in node.named_children:
                    if child.type == "var_spec_list":
                        specs.extend(c for c in child.named_children if c.type == "var_spec")
                owner["S"] += sum(s.child_by_field_name("value") is not None for s in specs)
            elif kind.endswith("_statement") and kind not in {"empty_statement", "labeled_statement"}:
                owner["errors"].append({"kind": "unsupported-go-statement", "syntax": kind, **position(node)})
        if kind == "if_statement":
            add(owner, node, "elif" if is_elif else "if", 1 if is_elif else 1 + nesting, nesting)
            consequence = node.child_by_field_name("consequence")
            alternative = node.child_by_field_name("alternative")
            for child in reversed(node.named_children):
                if child == alternative and child.type != "if_statement":
                    add(owner, child, "else", 1, nesting)
                controlled = child == consequence or child == alternative and child.type != "if_statement"
                pending.append((child, owner, nesting + int(controlled),
                                child == alternative and child.type == "if_statement", not controlled and child != alternative))
        elif kind == "for_statement":
            add(owner, node, "for", 1 + nesting, nesting)
            body = node.child_by_field_name("body")
            pending.extend((c, owner, nesting + int(c == body), False, c != body)
                           for c in reversed(node.named_children))
        elif kind in dispatches:
            add(owner, node, kind.removesuffix("_statement"), 1 + nesting, nesting)
            pending.extend((c, owner, nesting, False, c.type not in clauses)
                           for c in reversed(node.named_children))
        elif kind in clauses:
            # Case conditions/communications stay at dispatch nesting; their bodies nest.
            for child in reversed(node.named_children):
                is_body = child.type == "statement_list"
                pending.append((child, owner, nesting + int(is_body), False, not is_body))
        elif logical(node):
            parts, work = [], [node]
            while work:
                item = work.pop()
                if logical(item):
                    work.extend(reversed(item.children))
                else:
                    parts.append(item)
            previous = None
            for part in parts:
                if part.type in {"&&", "||"}:
                    if part.type != previous:
                        add(owner, part, "logical-run:" + part.type, 1, nesting)
                    previous = part.type
            pending.extend((p, owner, nesting, False, in_header) for p in reversed(parts) if p.is_named)
        else:
            pending.extend((c, owner, nesting, False, in_header) for c in reversed(node.named_children))
    return result


def measure(state: Path, source_paths: list[str], language: str, limits: dict):
    grammar = importlib.import_module("tree_sitter_" + ("javascript" if language == "javascript" else language))
    parser = Parser(Language(grammar.language()))
    units, files, errors = [], [], []
    total_nodes = 0
    validator = budget = policy = None
    if language == "bash":
        policy = limits["bash_validator"]
        started = time.monotonic()
        validator = validator_identity(policy)
        budget = {"files_remaining": policy["max_validations_per_snapshot"],
                  "seconds_remaining": policy["total_timeout_sec"] - (time.monotonic() - started)}
    for relative in source_paths:
        source = (state / relative).read_bytes()
        source.decode("utf-8")
        if language == "bash":
            tree, adaptations, validation = parse_with_radix_expansions(parser, source, policy, budget, validator)
        else:
            tree, adaptations, validation = parser.parse(source), [], None
        pending = [(tree.root_node, 0)]
        count, syntax_errors = 0, []
        while pending:
            node, depth = pending.pop()
            count += 1
            total_nodes += 1
            if count > limits["max_file_nodes"] or total_nodes > limits["max_total_nodes"] or depth > limits["max_ast_depth"]:
                raise ValueError("native syntax node/depth limit exceeded")
            if node.is_error or node.is_missing:
                syntax_errors.append({"kind": "syntax-error", "syntax": node.type, **position(node)})
            pending.extend((c, depth + 1) for c in reversed(node.children))
        if tree.root_node.has_error and not syntax_errors:
            syntax_errors.append({"kind": "syntax-root-error"})
        if syntax_errors:
            errors.extend({"path": relative, **e} for e in syntax_errors)
            files.append({"path": relative, "status": "inconclusive", "ast_nodes": count,
                          "lexical_adaptations": adaptations, "native_validation": validation})
            continue
        if language == "javascript":
            parsed = javascript_units(tree.root_node, source, relative)
            normalized = [{"path": u["path"], "name": u["name"], "kind": u["kind"],
                           "line": u["line"], "start_byte": u["start_byte"], "end_byte": u["end_byte"],
                           "G": u["g"], "S": u["meaningful_statement_count"],
                           "contributions": u["contributions"], "errors": u["unsupported"]} for u in parsed]
        else:
            normalized = (bash_units if language == "bash" else go_units)(tree.root_node, source, relative)
        units.extend(normalized)
        found = [{"path": relative, **e} for u in normalized for e in u["errors"]]
        errors.extend(found)
        files.append({"path": relative, "status": "inconclusive" if found else "pass", "ast_nodes": count,
                      "lexical_adaptations": adaptations, "native_validation": validation})
    return {"language": language, "version": VERSION, "files": files, "units": units, "errors": errors,
            "native_validator": validator,
            "adaptations": [{"path": f["path"], **a} for f in files for a in f.get("lexical_adaptations", [])],
            "G": sum(u["G"] for u in units) if not errors else None,
            "S": sum(u["S"] for u in units) if not errors else None,
            "status": "inconclusive" if errors else "pass"}
