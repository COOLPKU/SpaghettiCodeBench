"""Owned JavaScript units; counter reused unchanged from the v3 syntax adapter.

The NRB driver owns inventory, parser bounds, dependency pins and aggregation.
"""

FUNCTIONS = {
    "function_declaration", "function_expression", "generator_function_declaration",
    "generator_function", "arrow_function", "method_definition",
}

CLASSES = {"class", "class_declaration"}

LOOPS = {"for_statement", "for_in_statement", "while_statement", "do_statement"}

STATEMENTS = {
    "expression_statement", "if_statement", "for_statement", "for_in_statement",
    "while_statement", "do_statement", "switch_statement", "try_statement",
    "return_statement", "throw_statement", "break_statement", "continue_statement",
    "debugger_statement",
}

CONTEXTS = FUNCTIONS | CLASSES

STRUCTURAL_CONTROLS = LOOPS | {"catch_clause", "switch_statement"}

SUPPORTED = FUNCTIONS | CLASSES | LOOPS | STATEMENTS | {
    "program", "statement_block", "empty_statement", "comment", "hash_bang_line",
    "else_clause", "switch_body", "switch_case", "switch_default", "catch_clause",
    "finally_clause", "labeled_statement", "statement_identifier", "identifier",
    "variable_declaration", "lexical_declaration", "variable_declarator",
    "formal_parameters", "class_body", "class_heritage", "field_definition",
    "class_static_block", "computed_property_name", "property_identifier",
    "private_property_identifier", "shorthand_property_identifier",
    "shorthand_property_identifier_pattern", "assignment_pattern",
    "object_assignment_pattern", "array_pattern", "object_pattern", "rest_pattern",
    "pair_pattern", "parenthesized_expression", "binary_expression",
    "ternary_expression", "unary_expression", "update_expression",
    "assignment_expression", "augmented_assignment_expression", "sequence_expression",
    "call_expression", "new_expression", "member_expression", "subscript_expression",
    "arguments", "spread_element", "await_expression", "yield_expression",
    "object", "array", "pair", "string", "string_fragment", "escape_sequence",
    "template_string", "template_substitution", "regex", "regex_pattern", "regex_flags",
    "number", "true", "false", "null", "undefined", "this", "super", "meta_property",
    "import", "import_statement", "import_clause", "namespace_import", "named_imports",
    "import_specifier", "export_statement", "export_clause", "export_specifier",
    "namespace_export", "optional_chain",
}

def _position(node) -> dict:
    return {"line": node.start_point.row + 1, "column_utf8": node.start_point.column,
            "end_line": node.end_point.row + 1, "end_column_utf8": node.end_point.column,
            "start_byte": node.start_byte, "end_byte": node.end_byte}

def _file_units(root, source: bytes, path: str) -> list[dict]:
    units = []

    def make_unit(node, body, kind, parent=None):
        name_node = node.child_by_field_name("name")
        if kind == "module":
            name = "<module>"
        elif name_node is not None and name_node.end_byte - name_node.start_byte <= 160:
            name = source[name_node.start_byte:name_node.end_byte].decode("utf-8")
        else:
            name = f"<{kind}@{node.start_byte}>"
        qualified = f"{parent['qualified_name']}.{name}" if parent else name
        row = {"unit_id": f"{path}:{node.start_byte}:{node.end_byte}:{kind}",
               "path": path, "kind": kind, "name": name, "qualified_name": qualified,
               **_position(node), "body": _position(body),
               "header_owner": parent["unit_id"] if parent else None,
               "initial_nesting": 0, "g": 0, "meaningful_statement_count": 0,
               "contributions": [], "unsupported": []}
        units.append(row)
        return row

    module = make_unit(root, root, "module")
    # Each pending node has exactly one owner and one lexical nesting level.
    pending = [(root, module, 0, False)]

    def add(owner, node, rule, increment, nesting):
        owner["g"] += increment
        owner["contributions"].append({"rule": rule, "increment": increment,
                                       "nesting": nesting, **_position(node)})

    def logical(node):
        operator = node.child_by_field_name("operator")
        return (node.type == "binary_expression" and operator is not None
                and operator.type in {"&&", "||"})

    while pending:
        node, owner, nesting, is_elif = pending.pop()
        kind = node.type
        if kind not in SUPPORTED:
            owner["unsupported"].append({"kind": "unsupported-syntax", "syntax": kind,
                                          "path": path, **_position(node)})
        if kind in CONTEXTS:
            body = node.child_by_field_name("body")
            if body is None:
                owner["unsupported"].append({"kind": "missing-execution-body", "syntax": kind,
                                              "path": path, **_position(node)})
                continue
            unit_kind = ("class" if kind in CLASSES else "arrow" if kind == "arrow_function"
                         else "method" if kind == "method_definition" else "function")
            inner = make_unit(node, body, unit_kind, owner)
            if kind == "arrow_function" and body.type != "statement_block":
                inner["meaningful_statement_count"] = 1
            # Only the body switches owner; defaults/computed names/heritage stay outside.
            pending.extend((child, inner if child == body else owner,
                            0 if child == body else nesting, False)
                           for child in reversed(node.named_children))
            continue
        if kind in STATEMENTS:
            owner["meaningful_statement_count"] += 1
        elif kind in {"lexical_declaration", "variable_declaration"}:
            if node.parent.type not in {"for_statement", "for_in_statement"} and any(
                    child.type == "variable_declarator" and
                    child.child_by_field_name("value") is not None for child in node.named_children):
                owner["meaningful_statement_count"] += 1
        elif kind == "field_definition" and node.child_by_field_name("value") is not None:
            owner["meaningful_statement_count"] += 1
        elif kind == "export_statement":
            # Exported declarations are visited normally; only default expressions lack
            # an expression_statement node. Strings in `export ... from` are not workload.
            value = node.child_by_field_name("value")
            if value is not None and value.type not in CONTEXTS:
                owner["meaningful_statement_count"] += 1

        if kind == "if_statement":
            add(owner, node, "else-if" if is_elif else "if", 1 if is_elif else 1 + nesting, nesting)
            consequence = node.child_by_field_name("consequence")
            pending.extend((child, owner, nesting + int(child == consequence), False)
                           for child in reversed(node.named_children))
        elif kind == "else_clause":
            # Comments are named extras and cannot turn a direct else-if into an else.
            branches = [child for child in node.named_children if child.type != "comment"]
            direct_if = len(branches) == 1 and branches[0].type == "if_statement"
            if not direct_if:
                add(owner, node, "else", 1, nesting)
            pending.extend((child, owner, nesting if direct_if else nesting + 1,
                            direct_if and child.type == "if_statement")
                           for child in reversed(node.named_children))
        elif kind in STRUCTURAL_CONTROLS:
            add(owner, node, kind.removesuffix("_statement").removesuffix("_clause"),
                1 + nesting, nesting)
            body = node.child_by_field_name("body")
            # Switch-body clauses select their own expression/body nesting below.
            pending.extend((child, owner,
                            nesting + int(child == body and kind != "switch_statement"), False)
                           for child in reversed(node.named_children))
        elif kind in {"switch_case", "switch_default"}:
            value = node.child_by_field_name("value")
            pending.extend((child, owner, nesting + int(child != value), False)
                           for child in reversed(node.named_children))
        elif kind == "ternary_expression":
            add(owner, node, "ternary", 1 + nesting, nesting)
            condition = node.child_by_field_name("condition")
            pending.extend((child, owner, nesting + int(child != condition), False)
                           for child in reversed(node.named_children))
        elif logical(node):
            # Flatten only direct logical binary nodes; operands are visited once.
            parts = []
            work = [node]
            while work:
                part = work.pop()
                if logical(part):
                    work.extend(reversed(part.children))
                else:
                    parts.append(part)
            previous = None
            for part in parts:
                if part.type in {"&&", "||"}:
                    if part.type != previous:
                        add(owner, part, f"logical-run:{part.type}", 1, nesting)
                    previous = part.type
            pending.extend((part, owner, nesting, False) for part in reversed(parts) if part.is_named)
        else:
            pending.extend((child, owner, nesting, False) for child in reversed(node.named_children))
    for row in units:
        row["measurement_complete"] = not row["unsupported"]
        if row["unsupported"]:
            row["g"] = row["meaningful_statement_count"] = None
    return units
