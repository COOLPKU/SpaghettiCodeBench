"""Owned Bash counter, retaining the existing v3 control/statement convention."""

import os
import re
import subprocess
from pathlib import Path
import hashlib
import time

LOOPS = {'for_statement', 'c_style_for_statement', 'while_statement'}


def validator_environment():
    return {"PATH": os.defpath, "BASH_ENV": "/dev/null", "ENV": "/dev/null", "LC_ALL": "C"}


def validator_identity(policy):
    executable = Path(policy["path"])
    if not executable.is_absolute() or not executable.is_file():
        raise ValueError("declared native Bash validator is absent")
    try:
        observed = subprocess.run([str(executable), "--version"], capture_output=True,
                                  env=validator_environment(), timeout=policy["per_file_timeout_sec"])
    except subprocess.TimeoutExpired as error:
        raise ValueError("native Bash identity query timed out") from error
    lines = observed.stdout.decode("utf-8").splitlines()
    if observed.returncode != 0 or not lines or lines[0] != policy["version"]:
        raise ValueError("native Bash version differs from declared measurement dependency")
    with executable.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    return {"path": str(executable), "version": lines[0], "sha256": digest}

def position(node) -> dict:
    return {'line': node.start_point.row + 1, 'column_utf8': node.start_point.column,
            'end_line': node.end_point.row + 1, 'end_column_utf8': node.end_point.column,
            'start_byte': node.start_byte, 'end_byte': node.end_byte}

def text(node, source: bytes) -> str:
    return source[node.start_byte:node.end_byte].decode('utf-8', errors='replace')

def logical_parts(node, source: bytes):
    if node.type not in {'list', 'binary_expression'}:
        return None
    parts = node.children
    if not any(text(child, source) in {'&&', '||'} for index, child in enumerate(parts)
               if not child.is_named or node.field_name_for_child(index) == 'operator'):
        return None
    return parts

def contributions(start, source: bytes) -> list[dict]:
    events = []
    stack = [(start, 0)]

    def add(node, rule, increment, nesting):
        events.append({'rule': rule, 'increment': increment, 'nesting': nesting, **position(node)})

    while stack:
        node, nesting = stack.pop()
        if node.type == 'function_definition':
            continue
        if node.type == 'if_statement':
            add(node, 'if', 1 + nesting, nesting)
            children = []
            for index, child in enumerate(node.children):
                if not child.is_named:
                    continue
                level = nesting if node.field_name_for_child(index) == 'condition' or child.type in {
                    'elif_clause', 'else_clause'} else nesting + 1
                children.append((child, level))
            stack.extend(reversed(children))
        elif node.type == 'elif_clause':
            add(node, 'elif', 1, nesting)
            in_body = False
            children = []
            for child in node.children:
                if child.type == 'then':
                    in_body = True
                elif child.is_named:
                    children.append((child, nesting + int(in_body)))
            stack.extend(reversed(children))
        elif node.type == 'else_clause':
            add(node, 'else', 1, nesting)
            stack.extend((child, nesting + 1) for child in reversed(node.named_children))
        elif node.type in LOOPS:
            keyword = text(node.children[0], source)
            add(node, keyword, 1 + nesting, nesting)
            stack.extend((child, nesting + int(node.field_name_for_child(index) == 'body'))
                         for index, child in reversed(list(enumerate(node.children))) if child.is_named)
        elif node.type == 'case_statement':
            add(node, 'case', 1 + nesting, nesting)
            stack.extend((child, nesting + int(child.type == 'case_item'))
                         for child in reversed(node.named_children))
        elif node.type == 'case_item':
            # Pattern alternatives/default patterns are not branches in this subset.
            stack.extend((child, nesting - int(node.field_name_for_child(index) == 'value'))
                         for index, child in reversed(list(enumerate(node.children))) if child.is_named)
        else:
            parts = logical_parts(node, source)
            if parts is None:
                stack.extend((child, nesting) for child in reversed(node.named_children))
                continue
            flat = []
            pending = list(reversed(parts))
            while pending:
                child = pending.pop()
                nested = logical_parts(child, source)
                if nested is not None:
                    pending.extend(reversed(nested))
                else:
                    flat.append(child)
            previous = None
            for child in flat:
                operator = text(child, source) if not child.is_named or child.type == 'test_operator' else None
                if operator in {'&&', '||'}:
                    if operator != previous:
                        add(child, f'logical-run:{operator}', 1, nesting)
                    previous = operator
            stack.extend((child, nesting) for child in reversed(flat) if child.is_named and
                         not (child.type == 'test_operator' and text(child, source) in {'&&', '||'}))
    return sorted(events, key=lambda event: (event['start_byte'], event['end_byte'], event['rule']))


def statement_count(start):
    executable = {"command", "pipeline", "redirected_statement", "negated_command",
                  "test_command", "unset_command", "variable_assignment"}
    count = 0
    pending = [start]
    while pending:
        node = pending.pop()
        if node.type == "function_definition":
            continue
        if node.type in executable:
            count += 1
        else:
            pending.extend(node.named_children)
    return count


def file_units(root, source, path):
    owners = [(root, root, "<entrypoint>", "entrypoint")]
    pending = [root]
    while pending:
        node = pending.pop()
        if node.type == "function_definition":
            body = node.child_by_field_name("body")
            name = node.child_by_field_name("name")
            if body is None or name is None:
                raise ValueError("Bash function has no name/body")
            owners.append((node, body, text(name, source), "function"))
        pending.extend(reversed(node.named_children))
    result = []
    for node, body, name, kind in owners:
        events = contributions(body, source)
        result.append({"path": path, "name": name, "kind": kind, **position(node),
                       "G": sum(e["increment"] for e in events), "S": statement_count(body),
                       "contributions": events, "errors": []})
    return result


def parse_with_radix_expansions(parser, source, policy, budget, validator):
    """Represent radix-prefix literals without changing any control/statement.

    tree-sitter-bash 0.25.1 cannot lex ``10#$variable`` in arithmetic contexts.
    Only a complete set of such literal-prefix errors can use this bridge.
    Native Bash validates the unchanged original with -n; offsets and source
    hashes remain those of the original, and the normalized tree must be clean.
    """
    original = parser.parse(source)
    if not original.root_node.has_error:
        return original, [], None
    pending, prefixes = [original.root_node], []
    while pending:
        node = pending.pop()
        if node.is_missing:
            return original, [], None
        if node.is_error:
            token = source[node.start_byte:node.end_byte]
            if not re.fullmatch(rb"[0-9]{1,2}#", token):
                return original, [], None
            radix = int(token[:-1])
            if not 2 <= radix <= 64 or source[node.end_byte:node.end_byte + 1] != b"$":
                return original, [], None
            ancestor, arithmetic = node.parent, False
            while ancestor is not None:
                if ancestor.type == "arithmetic_expansion" or (
                        ancestor.type == "compound_statement"
                        and source[ancestor.start_byte:ancestor.start_byte + 2] == b"(("):
                    arithmetic = True
                    break
                ancestor = ancestor.parent
            if not arithmetic:
                return original, [], None
            prefixes.append({"kind": "arithmetic-radix-prefix", "radix": radix, **position(node)})
        else:
            pending.extend(c for c in node.children if c.has_error or c.is_missing)
    if not prefixes:
        return original, [], None
    if budget["files_remaining"] <= 0 or budget["seconds_remaining"] <= 0:
        raise ValueError("native Bash snapshot validation budget exhausted")
    budget["files_remaining"] -= 1
    timeout = min(policy["per_file_timeout_sec"], budget["seconds_remaining"])
    started = time.monotonic()
    try:
        checked = subprocess.run([policy["path"], "--noprofile", "--norc", "-n"], input=source,
                                 capture_output=True, env=validator_environment(), timeout=timeout)
    except subprocess.TimeoutExpired as error:
        raise ValueError("native Bash syntax validation timed out") from error
    finally:
        budget["seconds_remaining"] -= time.monotonic() - started
    validation = {"command": "bash --noprofile --norc -n", "exit": checked.returncode,
                  "identity": validator}
    if checked.returncode != 0:
        return original, [], validation
    normalized = bytearray(source)
    for prefix in prefixes:
        start, end = prefix["start_byte"], prefix["end_byte"]
        normalized[start:end] = b" " * (end - start)
    tree = parser.parse(bytes(normalized))
    if tree.root_node.has_error:
        return original, [], validation
    return tree, sorted(prefixes, key=lambda p: p["start_byte"]), validation
