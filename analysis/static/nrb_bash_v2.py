"""NRB v2 Bash coverage without accepting partial native syntax trees.

The frozen counter owns G/S.  This adapter adds two narrow, Bash-validated
lexical bridges: ``${array[@]: -name}`` becomes ``${array[@]:0-name}``, and
side-effect-free stdout/stderr redirects before a scalar-variable here-string
commute past that stdin redirect.  The latter retains a real here-string node,
not a substituted file-input operator.  Projected text is never executed.
Every moved byte is mapped back to the immutable original source.  Other parser
errors remain errors; this is not a claim to support every Bash extension.
"""
from __future__ import annotations

import bisect
import hashlib
import re
import subprocess
import time
from pathlib import Path

from tree_sitter import Language, Parser, Point
import tree_sitter_bash

from nrb_bash import (file_units, parse_with_radix_expansions, position,
                      validator_environment, validator_identity)

VERSION = "nrb-bash-full-coverage-v2"
_OFFSET = re.compile(
    rb'\$\{[a-zA-Z_][a-zA-Z_0-9]*\[(?:@|\*)\]:[ \t]+-[a-zA-Z_][a-zA-Z_0-9]*\}'
)
# No expansions, command substitutions, descriptor allocation, or stdin effects.
_OUTPUT = re.compile(rb'(?:[12]?>[ \t]*[a-zA-Z0-9_./-]+|[12]?>&[12])')
_SCALAR = re.compile(rb'"\$(?:[a-zA-Z_][a-zA-Z_0-9]*|\{[a-zA-Z_][a-zA-Z_0-9]*\})"')


def _walk(root, limits, accounting):
    pending, count, errors = [(root, 0)], 0, []
    while pending:
        node, depth = pending.pop()
        count += 1
        accounting["nodes"] += 1
        if (count > limits["max_file_nodes"] or
                accounting["nodes"] > limits["max_total_nodes"] or
                depth > limits["max_ast_depth"]):
            raise ValueError("native Bash syntax node/depth limit exceeded")
        if node.is_error or node.is_missing:
            errors.append({"kind": "syntax-error", "syntax": node.type, **position(node)})
        pending.extend((child, depth + 1) for child in reversed(node.children))
    if root.has_error and not errors:
        errors.append({"kind": "syntax-root-error"})
    return count, errors


def _validate_original(source, policy, budget, identity):
    if budget["files_remaining"] <= 0 or budget["seconds_remaining"] <= 0:
        raise ValueError("native Bash snapshot validation budget exhausted")
    budget["files_remaining"] -= 1
    started = time.monotonic()
    try:
        result = subprocess.run(
            [policy["path"], "--noprofile", "--norc", "-n"], input=source,
            capture_output=True, env=validator_environment(),
            timeout=min(policy["per_file_timeout_sec"], budget["seconds_remaining"]),
        )
    except subprocess.TimeoutExpired as error:
        raise ValueError("native Bash syntax validation timed out") from error
    finally:
        budget["seconds_remaining"] -= time.monotonic() - started
    return {"command": "bash --noprofile --norc -n", "exit": result.returncode,
            "identity": identity, "input": "unchanged-original",
            "sha256": hashlib.sha256(source).hexdigest(),
            "stdout": result.stdout.decode("utf-8", errors="replace"),
            "stderr": result.stderr.decode("utf-8", errors="replace")}


def _recipes(root, source):
    """Recognize complete constructs, never arbitrary ERROR byte ranges."""
    recipes, pending = [], [root]
    while pending:
        node = pending.pop()
        pending.extend(reversed(node.children))
        if not node.is_error:
            continue
        token = source[node.start_byte:node.end_byte]
        if (_OFFSET.fullmatch(token) and node.parent is not None and
                node.parent.type == "string"):
            minus = token.index(b"-", token.index(b"]:"))
            offset = node.start_byte + minus - 1
            recipes.append({"start": offset, "end": offset + 1,
                            "pieces": [(offset, offset + 1)], "replacement": b"0",
                            "evidence": {"kind": "negative-array-offset-zero-origin",
                                         **position(node),
                                         "original": token.decode("ascii"),
                                         "projected": (token[:minus - 1] + b"0" + token[minus:]).decode("ascii"),
                                         "semantics": "arithmetic unary -name equals 0-name; no executable node removed"}})
            continue
        if (token != b"<<" or node.parent is None or
                node.parent.type != "redirected_statement"):
            continue
        children = node.parent.named_children
        try:
            index = children.index(node)
        except ValueError:
            continue
        if index < 2 or index + 1 != len(children) - 1:
            continue
        body, preceding, tail = children[0], children[1:index], children[index + 1]
        if (body.type != "command" or not preceding or tail.type != "file_redirect" or
                any(child.type.endswith("_redirect") for child in body.named_children) or
                tail.start_byte != node.end_byte or
                source[tail.start_byte:tail.start_byte + 1] != b"<"):
            continue
        operand = source[tail.start_byte + 1:tail.end_byte].strip(b" \t")
        if not _SCALAR.fullmatch(operand):
            continue
        valid, previous_end = True, body.end_byte
        for redirect in preceding:
            gap = source[previous_end:redirect.start_byte]
            if (redirect.type != "file_redirect" or not gap or gap.strip(b" \t") or
                    not _OUTPUT.fullmatch(source[redirect.start_byte:redirect.end_byte])):
                valid = False
                break
            previous_end = redirect.end_byte
        gap = source[previous_end:node.start_byte]
        if not valid or not gap or gap.strip(b" \t"):
            continue
        start, end = preceding[0].start_byte, tail.end_byte
        # Move the complete here-string and its simple expansion, preserving the
        # relative order of output redirects (in particular >file before 2>&1).
        pieces = [(node.start_byte, end), (previous_end, node.start_byte),
                  (start, previous_end)]
        recipes.append({"start": start, "end": end, "pieces": pieces,
                        "replacement": b"".join(source[a:b] for a, b in pieces),
                        "evidence": {"kind": "commuting-output-before-herestring",
                                     **position(node.parent),
                                     "projection_start_byte": start,
                                     "projection_end_byte": end,
                                     "original": source[start:end].decode("utf-8"),
                                     "projected": b"".join(source[a:b] for a, b in pieces).decode("utf-8"),
                                     "original_herestring_start_byte": node.start_byte,
                                     "original_herestring_end_byte": end,
                                     "output_redirect_count": len(preceding),
                                     "semantics": "stdin here-string commutes with expansion-free stdout/stderr redirects; output redirect order and every executable operand retained"}})
    return sorted(recipes, key=lambda item: item["start"])


def _project(source, recipes):
    chunks, segments, cursor = [], [], 0
    for recipe in recipes:
        start, end = recipe["start"], recipe["end"]
        if start < cursor:
            raise ValueError("overlapping native Bash lexical adaptations")
        if cursor < start:
            chunks.append(source[cursor:start])
            segments.append((cursor, start, cursor))
        replacement = recipe["replacement"]
        if len(replacement) != end - start:
            raise ValueError("native Bash lexical adaptation changes byte length")
        chunks.append(replacement)
        projected = start
        for original_start, original_end in recipe["pieces"]:
            segments.append((projected, projected + original_end - original_start, original_start))
            projected += original_end - original_start
        if projected != end:
            raise ValueError("incomplete native Bash lexical source map")
        cursor = end
    if cursor < len(source):
        chunks.append(source[cursor:])
        segments.append((cursor, len(source), cursor))
    projected = b"".join(chunks)
    if [i for i, value in enumerate(source) if value == 10] != [i for i, value in enumerate(projected) if value == 10]:
        raise ValueError("native Bash lexical adaptation changes line offsets")
    return projected, segments


class _OriginalNode:
    """The frozen counter sees original positions on a fully clean native AST."""
    def __init__(self, node, segments, lines):
        self._node, self._segments, self._lines = node, segments, lines
        spans = [(origin + max(node.start_byte, a) - a,
                  origin + min(node.end_byte, b) - a)
                 for a, b, origin in segments if a < node.end_byte and b > node.start_byte]
        if spans:
            self.start_byte = min(a for a, _ in spans)
            self.end_byte = max(b for _, b in spans)
        else:
            self.start_byte = self.end_byte = node.start_byte

    def __getattr__(self, name):
        return getattr(self._node, name)

    def _point(self, offset):
        row = bisect.bisect_right(self._lines, offset) - 1
        # nrb_bash.position uses Point.row/column rather than tuple indexing.
        return Point(row, offset - self._lines[row])

    @property
    def start_point(self):
        return self._point(self.start_byte)

    @property
    def end_point(self):
        return self._point(self.end_byte)

    def _wrap(self, node):
        return None if node is None else _OriginalNode(node, self._segments, self._lines)

    @property
    def children(self):
        return [self._wrap(child) for child in self._node.children]

    @property
    def named_children(self):
        return [self._wrap(child) for child in self._node.named_children]

    def child_by_field_name(self, name):
        return self._wrap(self._node.child_by_field_name(name))


def _projection_shapes(root, adaptations):
    """Reject a clean parse if commuting redirects changed executable shape."""
    expected = [item for item in adaptations
                if item["kind"] == "commuting-output-before-herestring"]
    pending, matched = [root], set()
    while pending:
        node = pending.pop()
        pending.extend(reversed(node.named_children))
        if node.type != "redirected_statement":
            continue
        for index, item in enumerate(expected):
            if node.start_byte != item["start_byte"] or node.end_byte != item["end_byte"]:
                continue
            children = node.named_children
            if not children or children[0].type != "command":
                continue
            redirects = children[1:]
            here = [child for child in children[0].named_children
                    if child.type == "herestring_redirect"]
            if (len(redirects) == item["output_redirect_count"] and
                    all(child.type == "file_redirect" for child in redirects) and
                    len(here) == 1 and
                    here[0].start_byte == item["original_herestring_start_byte"] and
                    here[0].end_byte == item["original_herestring_end_byte"]):
                matched.add(index)
                item["projected_shape"] = "one redirected_statement; command with one genuine herestring_redirect; unchanged output file_redirect count"
    return [{"kind": "projection-shape-error", "adaptation": item}
            for index, item in enumerate(expected) if index not in matched]


def measure(state: Path, source_paths: list[str], limits: dict) -> dict:
    policy = limits["bash_validator"]
    started = time.monotonic()
    identity = validator_identity(policy)
    budget = {"files_remaining": policy["max_validations_per_snapshot"],
              "seconds_remaining": policy["total_timeout_sec"] - (time.monotonic() - started)}
    parser = Parser(Language(tree_sitter_bash.language()))
    files, units, errors, accounting = [], [], [], {"nodes": 0}
    for relative in source_paths:
        source = (state / relative).read_bytes()
        source.decode("utf-8")
        original = parser.parse(source)
        count, original_errors = _walk(original.root_node, limits, accounting)
        tree, adaptations, validation = original, [], None
        projected_validation, projected, segments = None, source, None
        syntax_errors = original_errors
        if original_errors:
            # Retain the released radix bridge exactly, including its declared
            # native validation budget.  It never accepts mixed unknown errors.
            tree, radix, validation = parse_with_radix_expansions(
                parser, source, policy, budget, identity)
            if radix:
                adaptations = radix
                projected = bytearray(source)
                for item in radix:
                    projected[item["start_byte"]:item["end_byte"]] = b" " * (item["end_byte"] - item["start_byte"])
                projected = bytes(projected)
                count, syntax_errors = _walk(tree.root_node, limits, accounting)
                validation.update({"input": "unchanged-original", "sha256": hashlib.sha256(source).hexdigest()})
            elif validation is not None and validation["exit"] != 0:
                syntax_errors = [{"kind": "native-bash-invalid-syntax", "validation": validation}, *original_errors]
            else:
                # No lexical projection, including recipe construction, precedes
                # successful validation of the unchanged original source bytes.
                validation = validation or _validate_original(source, policy, budget, identity)
                if validation["exit"] != 0:
                    syntax_errors = [{"kind": "native-bash-invalid-syntax", "validation": validation}, *original_errors]
                else:
                    recipes = _recipes(original.root_node, source)
                    if recipes:
                        projected, segments = _project(source, recipes)
                        tree, radix, projected_validation = parse_with_radix_expansions(
                            parser, projected, policy, budget, identity)
                        lines = [0] + [i + 1 for i, byte in enumerate(source) if byte == 10]
                        mapped = _OriginalNode(tree.root_node, segments, lines)
                        count, syntax_errors = _walk(mapped, limits, accounting)
                        adaptations = [recipe["evidence"] for recipe in recipes]
                        adaptations.extend(radix)
                        if radix:
                            adjusted = bytearray(projected)
                            for item in radix:
                                adjusted[item["start_byte"]:item["end_byte"]] = b" " * (item["end_byte"] - item["start_byte"])
                            projected = bytes(adjusted)
                        if projected_validation is not None:
                            projected_validation["input"] = "semantics-preserving-projection-before-radix"
                        if not syntax_errors:
                            syntax_errors = _projection_shapes(mapped, adaptations)
                        if syntax_errors:
                            syntax_errors = [{"kind": "projection-incomplete", "original_errors": original_errors}, *syntax_errors]
        row = {"path": relative, "status": "inconclusive" if syntax_errors else "pass",
               "ast_nodes": count, "source_bytes": len(source),
               "source_sha256": hashlib.sha256(source).hexdigest(),
               "projected_sha256": hashlib.sha256(projected).hexdigest(),
               "original_syntax_errors": original_errors,
               "lexical_adaptations": adaptations, "native_validation": validation,
               "projected_native_validation": projected_validation,
               "coverage": {"selected_bytes": len(source), "complete_clean_ast": not syntax_errors,
                            "counter": "frozen nrb_bash.file_units", "original_offsets": True}}
        if segments is not None:
            row["projection_source_map"] = [
                {"projected_start_byte": a, "projected_end_byte": b, "original_start_byte": origin,
                 "original_end_byte": origin + b - a} for a, b, origin in segments]
        files.append(row)
        if syntax_errors:
            errors.extend({"path": relative, **error} for error in syntax_errors)
            continue
        root = tree.root_node
        if segments is not None:
            lines = [0] + [i + 1 for i, byte in enumerate(source) if byte == 10]
            root = _OriginalNode(root, segments, lines)
        measured = file_units(root, source, relative)
        units.extend(measured)
        found = [{"path": relative, **error} for unit in measured for error in unit["errors"]]
        errors.extend(found)
        if found:
            row["status"] = "inconclusive"
    return {"language": "bash", "version": VERSION, "files": files, "units": units,
            "errors": errors, "native_validator": identity,
            "adaptations": [{"path": row["path"], **item} for row in files for item in row["lexical_adaptations"]],
            "coverage": {"selected_files": len(source_paths), "reported_files": len(files),
                         "complete_clean_ast_files": sum(row["coverage"]["complete_clean_ast"] for row in files),
                         "parser_nodes_visited": accounting["nodes"],
                         "native_validations_used": policy["max_validations_per_snapshot"] - budget["files_remaining"],
                         "native_validation_seconds_remaining": budget["seconds_remaining"]},
            "G": None if errors else sum(unit["G"] for unit in units),
            "S": None if errors else sum(unit["S"] for unit in units),
            "status": "inconclusive" if errors else "pass"}
