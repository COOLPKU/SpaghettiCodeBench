"""Source-only repository burden features; no target program is executed.

API: file_features(bytes, language, repository_relative_path), aggregate(file_rows),
analyzer_identity(). Cache identities bind source bytes, language, path and code.
Python/Go/JS/Bash retain frozen execution-owner control counters; native configured
C rows can be supplied by repo_burden_c_projection. Direct C file_features remains
a separate raw, unpreprocessed tree-sitter control projection, not libclang NRB.
Any ERROR/missing node invalidates scoring; no partial error tree supplies tokens.

Literal strings/text segments retain exact spelling, including meaningful spaces.
Executable string interpolations use ordinary lexical tokens, excluding expression
comments/formatting. Python requires interpolation-aware tokenize (Python 3.12+)
for f-strings; an older tokenizer returns explicit incompleteness rather than
claiming opaque expression text is comment/formatting independent.

Clone windows are 40 tokens with an earlier NONOVERLAPPING same-file occurrence,
rolling 128-bit lookup plus exact token-digest-sequence verification, and unioned
redundant coverage. BLAKE2b-128 spelling collisions are assumed negligible.

Graph edges are conservative explicit selected-source dependencies, not calls or
a complete runtime graph. Python records module bindings and distinguishes known
attributes from modules; ambiguous/dynamic from-imports remain unresolved. Both
import forms include available ancestor initializers. JS require is recognized
only without any file-local binding/reassignment or explicit dynamic-scope hazard
(a conservative file-wide check, not a claim of full scope analysis). C quoted
includes search the including directory then ordered project include directories;
angle includes search ordered project directories before external classification.
Absent explicit c_project_include_dirs metadata, the order is reconstructed from
all selected C parents exactly as nrb_c_v2 does. No suffix guessing is used.
"""
from __future__ import annotations

import ast
from collections import defaultdict
from functools import lru_cache
import hashlib
import importlib
import importlib.metadata
import io
import json
from pathlib import Path
import posixpath
import re
import sys
import subprocess
import tokenize

VERSION = "repo-burden-source-v2-static-bindings"
C_CONTROL_VERSION = "c-raw-unpreprocessed-controls-v1"
CLONE_WINDOW = 40
_ROOT = Path(__file__).resolve().parent
_RUNNER = _ROOT  # release layout: analyzer and NRB modules ship together
if str(_RUNNER) not in sys.path:
    sys.path.append(str(_RUNNER))


@lru_cache(maxsize=1)
def analyzer_identity():
    names = [Path(__file__), _ROOT / "nrb_bash_v2.py",
             _ROOT / "measurement_rules_all_family_v2.json"]
    names.extend(_RUNNER / name for name in (
        "nrb_bash.py", "nrb_treesitter.py", "nrb_javascript.py",
        "prototype_pattern_cognitive.py", "static_source_context.py",
        "structural_candidates.py", "python_relationship_graph.py"))
    packages = {}
    for name in ("tree-sitter", "tree-sitter-c", "tree-sitter-go",
                 "tree-sitter-javascript", "tree-sitter-bash"):
        try:
            packages[name] = importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:
            packages[name] = None
    policy = json.loads((_ROOT / "measurement_rules_all_family_v2.json").read_text())["bash_validator"]
    identity = {"version": VERSION, "python": sys.version,
                "implementations": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in names},
                "packages": packages,
                "bash_executable_sha256": hashlib.sha256(Path(policy["path"]).read_bytes()).hexdigest()}
    return hashlib.sha256(json.dumps(identity, sort_keys=True).encode()).hexdigest()


def _token(value):
    return hashlib.blake2b(value, digest_size=16, person=b"repo-burden-v1").hexdigest()


def _position(node):
    return {"line": node.start_point.row + 1, "start_byte": node.start_byte,
            "end_byte": node.end_byte}


def _nodes(root):
    pending = [root]
    while pending:
        node = pending.pop()
        yield node
        pending.extend(reversed(node.children))


def _syntax_errors(root):
    errors = [{"kind": "syntax-error", "syntax": n.type, **_position(n)}
              for n in _nodes(root) if n.is_error or n.is_missing]
    if root.has_error and not errors:
        errors.append({"kind": "syntax-root-error"})
    return errors


def _python_binding_names(node):
    """Names a statement may bind; nested definition bodies do not bind its module."""
    result, pending = set(), [node]
    while pending:
        item = pending.pop()
        if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            result.add(item.name)
            continue
        if isinstance(item, ast.Lambda):
            continue
        if isinstance(item, ast.Name) and isinstance(item.ctx, (ast.Store, ast.Del)):
            result.add(item.id)
        elif isinstance(item, ast.Import):
            result.update(a.asname or a.name.split(".")[0] for a in item.names)
        elif isinstance(item, ast.ImportFrom):
            result.update(a.asname or a.name for a in item.names if a.name != "*")
        elif isinstance(item, ast.ExceptHandler) and item.name:
            result.add(item.name)
        elif isinstance(item, (ast.MatchAs, ast.MatchStar)) and item.name:
            result.add(item.name)
        elif isinstance(item, ast.MatchMapping) and item.rest:
            result.add(item.rest)
        if not isinstance(item, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            pending.extend(ast.iter_child_nodes(item))
    return result


def _python_bindings(tree):
    """Final explicit module-binding projection, not runtime value inference."""
    bindings, hazards = {}, []
    for statement in tree.body:
        if isinstance(statement, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
            bindings[statement.name] = {"kind": "attribute"}
            if statement.name == "__getattr__":
                hazards.append("module-__getattr__")
            continue
        if isinstance(statement, ast.Import):
            for alias in statement.names:
                bindings[alias.asname or alias.name.split(".")[0]] = {
                    "kind": "module", "target": alias.name if alias.asname else alias.name.split(".")[0], "level": 0}
            continue
        if isinstance(statement, ast.ImportFrom):
            for alias in statement.names:
                if alias.name == "*":
                    hazards.append("wildcard-import")
                else:
                    bound = alias.asname or alias.name
                    bindings[bound] = {"kind": "from", "target": statement.module or "",
                                       "level": statement.level, "name": alias.name,
                                       "prior": bindings.get(alias.name, {"kind": "absent"})}
            continue
        if isinstance(statement, (ast.Assign, ast.AnnAssign)):
            if isinstance(statement, ast.AnnAssign) and statement.value is None:
                continue
            targets = statement.targets if isinstance(statement, ast.Assign) else [statement.target]
            value = statement.value
            for target in targets:
                for name in _python_binding_names(target):
                    previous = bindings.get(value.id, {"kind": "attribute"}) if isinstance(value, ast.Name) else None
                    while previous is not None and previous.get("kind") == "alias":
                        previous = previous["binding"]
                    bindings[name] = ({"kind": "alias", "name": value.id, "binding": previous}
                                      if isinstance(target, ast.Name) and isinstance(value, ast.Name)
                                      else {"kind": "attribute"})
        else:
            for name in _python_binding_names(statement):
                bindings[name] = {"kind": "unknown", "reason": "conditional-deleted-or-nontrivial-binding"}
        # Explicit namespace mutation/evaluation is a barrier to absent-name proof.
        pending = [statement]
        while pending:
            item = pending.pop()
            if isinstance(item, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.Lambda)):
                continue
            if isinstance(item, ast.ImportFrom) and any(a.name == "*" for a in item.names):
                hazards.append("conditional-wildcard-import")
            if isinstance(item, ast.Call) and isinstance(item.func, ast.Name) and item.func.id in {
                    "exec", "eval", "globals", "locals", "vars", "setattr", "delattr"}:
                hazards.append("explicit-dynamic-namespace-operation")
            pending.extend(ast.iter_child_nodes(item))
    # Walrus writes in expressions/headers/comprehensions defeat absent-name proof.
    # File-wide overapproximation is deliberate: unresolved is safer than a false
    # package-submodule dependency, including when the write is function-local.
    for node in ast.walk(tree):
        if isinstance(node, ast.NamedExpr):
            for name in _python_binding_names(node.target):
                bindings[name] = {"kind": "unknown",
                                  "reason": "assignment-expression-binding-uncertainty"}
    if "__getattr__" in bindings:
        hazards.append("module-__getattr__")
    return {"bindings": bindings, "uncertainties": sorted(set(hazards)),
            "policy": "explicit final module bindings; conditional/deleted names uncertain; dynamic mutation not executed"}


def _python(source, path):
    from python_relationship_graph import _Graph, _measure_control_units

    compile(source, path, "exec", dont_inherit=True)
    tree = ast.parse(source, filename=path)
    encoding, _ = tokenize.detect_encoding(io.BytesIO(source).readline)
    text = source.decode(encoding)
    lexical = list(tokenize.generate_tokens(io.StringIO(text).readline))
    ignored = {tokenize.ENCODING, tokenize.ENDMARKER, tokenize.COMMENT,
               tokenize.NL, tokenize.NEWLINE, tokenize.INDENT, tokenize.DEDENT}
    if any(t.type == tokenize.STRING and re.match(r"(?i)^[rub]*f|^f", t.string) for t in lexical):
        raise ValueError("opaque f-string token: interpolation-aware Python 3.12+ tokenize required")
    tokens = [_token(t.string.encode("utf-8")) for t in lexical if t.type not in ignored and t.string]
    if any(t.type == tokenize.ERRORTOKEN and not t.string.isspace() for t in lexical):
        raise ValueError("Python tokenizer produced ERRORTOKEN")
    graph = _Graph({}, resolve_relationships=False)
    scope = graph.scope(tree, None, path, text)
    for statement in tree.body:
        graph.scan(statement, scope)
    _measure_control_units(tree, text, graph.nodes)
    units = [{"name": u["qualified_name"], "kind": u["kind"], "line": u["line"],
              "end_line": u["end_line"], "G": u["cognitive_value"]} for u in graph.nodes]
    errors = [e for u in graph.nodes for e in u["unsupported"]]
    declarations = []
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            declarations.extend({"kind": "python-import", "target": a.name, "level": 0,
                                 "line": node.lineno} for a in node.names)
        elif isinstance(node, ast.ImportFrom):
            declarations.append({"kind": "python-from", "target": node.module or "", "level": node.level,
                                 "names": [a.name for a in node.names], "line": node.lineno})
        elif isinstance(node, ast.Call) and ((isinstance(node.func, ast.Name) and node.func.id == "__import__")
                or (isinstance(node.func, ast.Attribute) and node.func.attr == "import_module")):
            declarations.append({"kind": "dynamic-import", "target": None, "line": node.lineno})
    return tokens, units, declarations, errors, _python_bindings(tree)


@lru_cache(maxsize=4)
def _parser(language):
    from tree_sitter import Language, Parser
    grammar = importlib.import_module("tree_sitter_" + language)
    return Parser(Language(grammar.language()))


def _bash_tree(parser, source):
    import nrb_bash_v2 as adapter
    from nrb_bash import parse_with_radix_expansions, validator_identity

    tree = parser.parse(source)
    original_errors = _syntax_errors(tree.root_node)
    if not original_errors:
        return tree.root_node, [], [], []
    policy = json.loads((_ROOT / "measurement_rules_all_family_v2.json").read_text())["bash_validator"]
    identity = validator_identity(policy)
    budget = {"files_remaining": policy["max_validations_per_snapshot"], "seconds_remaining": policy["total_timeout_sec"]}
    tree, radix, validation = parse_with_radix_expansions(parser, source, policy, budget, identity)
    if radix:
        return tree.root_node, radix, _syntax_errors(tree.root_node), radix
    validation = validation or adapter._validate_original(source, policy, budget, identity)
    if validation["exit"] != 0:
        return tree.root_node, [], [{"kind": "native-bash-invalid-syntax", "validation": validation}, *original_errors], []
    recipes = adapter._recipes(tree.root_node, source)
    if not recipes:
        return tree.root_node, [], original_errors, []
    projected, segments = adapter._project(source, recipes)
    tree, radix, _ = parse_with_radix_expansions(parser, projected, policy, budget, identity)
    lines = [0] + [i + 1 for i, b in enumerate(source) if b == 10]
    mapped = adapter._OriginalNode(tree.root_node, segments, lines)
    adaptations = [recipe["evidence"] for recipe in recipes] + radix
    return mapped, adaptations, _syntax_errors(mapped) + adapter._projection_shapes(mapped, adaptations), radix


def _native_tokens(root, source, radix=()):
    atomic = {"string", "raw_string", "translated_string", "ansi_c_string", "raw_string_literal",
              "interpreted_string_literal", "string_literal", "char_literal", "character_literal",
              "template_string", "regex", "heredoc_body"}
    executable = {"template_substitution", "command_substitution", "process_substitution",
                  "arithmetic_expansion", "arithmetic_substitution", "expansion", "simple_expansion"}
    comments = {"comment", "hash_bang_line", "shebang"}
    spans, pending = [], [root]
    while pending:
        node = pending.pop()
        if node.type in comments:
            continue
        if node.type in atomic:
            # Keep maximal literal text segments atomic, but never swallow code.
            holes, work = [], list(reversed(node.children))
            while work:
                child = work.pop()
                if child.type in executable:
                    holes.append(child)
                else:
                    work.extend(reversed(child.children))
            holes.sort(key=lambda child: (child.start_byte, child.end_byte))
            cursor = node.start_byte
            for hole in holes:
                if hole.start_byte < cursor:
                    raise ValueError("overlapping interpolation source spans")
                if cursor < hole.start_byte:
                    spans.append((cursor, hole.start_byte, source[cursor:hole.start_byte]))
                pending.append(hole)
                cursor = hole.end_byte
            if cursor < node.end_byte:
                spans.append((cursor, node.end_byte, source[cursor:node.end_byte]))
        elif not node.children:
            value = source[node.start_byte:node.end_byte]
            if value and not value.isspace():
                spans.append((node.start_byte, node.end_byte, value))
        else:
            pending.extend(reversed(node.children))
    for item in radix:
        start, end = item["start_byte"], item["end_byte"]
        if not any(a <= start and end <= b for a, b, _ in spans):
            spans.append((start, end, source[start:end]))
    spans.sort(key=lambda item: (item[0], item[1]))
    return [_token(value) for _, _, value in spans]


def _literal(node, source):
    if node is None:
        return None
    raw = source[node.start_byte:node.end_byte].decode("utf-8")
    if node.type == "raw_string" and len(raw) >= 2 and raw[0] == raw[-1] == "'":
        return raw[1:-1]  # Bash single quotes: $, backticks and backslashes are literal.
    if node.type in {"string", "string_literal", "interpreted_string_literal", "raw_string_literal"}:
        if len(raw) >= 2 and raw[0] == raw[-1] and raw[0] in "\"'`":
            inner = raw[1:-1]
            if "\\" not in inner and "$" not in inner and "`" not in inner:
                return inner
    if node.type in {"word", "command_name"} and not any(c in raw for c in "$`\\*?[]{}"):
        return raw
    return None


def _js_require_uncertainties(root, source):
    """File-wide exclusion intentionally errs toward unresolved, never false loader edges."""
    hazards = set()
    binders = {"variable_declarator", "function_declaration", "function_expression",
               "generator_function_declaration", "generator_function", "class_declaration",
               "class", "catch_clause", "arrow_function"}
    identifiers = {"identifier", "shorthand_property_identifier_pattern"}

    def contains_require(node):
        return node is not None and any(n.type in identifiers and source[n.start_byte:n.end_byte] == b"require"
                                        for n in _nodes(node))

    for node in _nodes(root):
        if node.type == "formal_parameters" and contains_require(node):
            hazards.add("file-local-require-parameter")
        elif node.type == "import_clause" and contains_require(node):
            hazards.add("file-local-require-import-binding")
        elif node.type in binders and any(contains_require(node.child_by_field_name(field))
                                          for field in ("name", "parameter", "parameters")):
            hazards.add("file-local-require-binding")
        elif node.type in {"assignment_expression", "augmented_assignment_expression", "for_in_statement", "update_expression"}:
            if contains_require(node.child_by_field_name("left")) or (
                    node.type == "update_expression" and contains_require(node.child_by_field_name("argument"))):
                hazards.add("file-local-require-reassignment")
        elif node.type == "with_statement":
            hazards.add("dynamic-with-scope")
        elif node.type == "call_expression":
            function = node.child_by_field_name("function")
            if function is not None and source[function.start_byte:function.end_byte] == b"eval":
                hazards.add("explicit-eval-scope-uncertainty")
    return sorted(hazards)


def _declarations(root, source, language):
    result = []
    require_hazards = _js_require_uncertainties(root, source) if language == "javascript" else []
    for node in _nodes(root):
        if language == "c" and node.type == "preproc_include":
            value = node.child_by_field_name("path")
            target = _literal(value, source)
            system = value is not None and value.type == "system_lib_string"
            if system:
                target = source[value.start_byte + 1:value.end_byte - 1].decode("utf-8")
            result.append({"kind": "c-include", "target": target, "system": system, **_position(node)})
        elif language == "go" and node.type == "import_spec":
            result.append({"kind": "go-import", "target": _literal(node.child_by_field_name("path"), source), **_position(node)})
        elif language == "javascript":
            if node.type in {"import_statement", "export_statement"}:
                value = node.child_by_field_name("source")
                if value is not None:
                    result.append({"kind": "js-import", "target": _literal(value, source), "loader": "syntax-import", **_position(node)})
            elif node.type == "call_expression":
                function = node.child_by_field_name("function")
                name = source[function.start_byte:function.end_byte] if function is not None else b""
                if name in {b"require", b"import"}:
                    args = node.child_by_field_name("arguments")
                    children = [n for n in args.named_children if n.type != "comment"] if args else []
                    target = _literal(children[0], source) if len(children) == 1 else None
                    item = {"kind": "js-import", "target": target, "loader": name.decode(), **_position(node)}
                    if name == b"require" and require_hazards:
                        item.update(literal_target=target, target=None, uncertainties=require_hazards,
                                    unresolved_reason="require-loader-binding-not-established")
                    result.append(item)
        elif language == "bash" and node.type == "command":
            name = node.child_by_field_name("name")
            if name is not None and source[name.start_byte:name.end_byte] in {b"source", b"."}:
                args = [c for c in node.named_children if c.start_byte > name.end_byte
                        and not c.type.endswith("redirect") and c.type != "comment"]
                result.append({"kind": "bash-source", "target": _literal(args[0], source) if args else None, **_position(node)})
    return result


def _c_units(root, source):
    """Raw-C control projection; function bodies reset lexical control nesting."""
    units = [{"name": "<module>", "kind": "module", "line": 1, "G": 0}]
    pending = [(root, units[0], 0, False)]
    loops = {"for_statement", "while_statement", "do_statement", "switch_statement"}

    def logical(node):
        operator = node.child_by_field_name("operator")
        return node.type == "binary_expression" and operator is not None and operator.type in {"&&", "||"}

    while pending:
        node, owner, depth, elif_ = pending.pop()
        if node.type == "function_definition":
            declaration = node.child_by_field_name("declarator")
            owner = {"name": source[declaration.start_byte:declaration.end_byte].decode("utf-8") if declaration else "<function>",
                     "kind": "function", **_position(node), "G": 0}
            units.append(owner)
            body = node.child_by_field_name("body")
            if body is not None:
                pending.append((body, owner, 0, False))
        elif node.type == "if_statement":
            owner["G"] += 1 if elif_ else 1 + depth
            consequence, alternative = (node.child_by_field_name(name) for name in ("consequence", "alternative"))
            for child in reversed(node.named_children):
                direct = child == alternative and child.type == "else_clause"
                if direct:
                    branches = [c for c in child.named_children if c.type != "comment"]
                    is_elif = len(branches) == 1 and branches[0].type == "if_statement"
                    if not is_elif:
                        owner["G"] += 1
                    pending.extend((c, owner, depth if is_elif else depth + 1, is_elif) for c in reversed(branches))
                else:
                    pending.append((child, owner, depth + int(child == consequence), False))
        elif node.type in loops or node.type == "conditional_expression":
            owner["G"] += 1 + depth
            body, condition = node.child_by_field_name("body"), node.child_by_field_name("condition")
            pending.extend((c, owner, depth + int(c == body or node.type == "conditional_expression" and c != condition), False)
                           for c in reversed(node.named_children))
        elif logical(node):
            parts, work = [], [node]
            while work:
                item = work.pop()
                if logical(item):
                    work.extend(reversed(item.children))
                else:
                    parts.append(item)
            previous = None
            for item in parts:
                if item.type in {"&&", "||"}:
                    owner["G"] += int(item.type != previous)
                    previous = item.type
            pending.extend((p, owner, depth, False) for p in reversed(parts) if p.is_named)
        else:
            pending.extend((c, owner, depth, False) for c in reversed(node.named_children))
    return units


def file_features(source: bytes, language: str, path: str) -> dict:
    sha = hashlib.sha256(source).hexdigest()
    identity = analyzer_identity()
    row = {"path": path, "language": language, "sha256": sha, "analyzer_identity": identity,
           "cache_key": hashlib.sha256(json.dumps([identity, sha, language, path]).encode()).hexdigest(),
           "source_bytes": len(source), "token_count": None, "tokens": [], "G": None,
           "unit_G": [], "units": [], "dependencies": [], "complete": False,
           "errors": [], "adaptations": [], "token_identity": "blake2b-128-exact-spelling-v1"}
    try:
        if posixpath.isabs(path) or posixpath.normpath(path) != path or path == ".." or path.startswith("../"):
            raise ValueError("path must be canonical repository-relative POSIX path")
        if language == "python":
            tokens, units, declarations, errors, row["python_bindings"] = _python(source, path)
        elif language in {"c", "go", "javascript", "bash"}:
            source.decode("utf-8")
            parser, radix = _parser(language), []
            if language == "bash":
                root, row["adaptations"], errors, radix = _bash_tree(parser, source)
            else:
                root = parser.parse(source).root_node
                errors = _syntax_errors(root)
            if errors:
                row["errors"] = errors
                return row
            tokens, declarations = _native_tokens(root, source, radix), _declarations(root, source, language)
            if language == "go":
                from nrb_treesitter import go_units
                units = go_units(root, source, path)
                errors = [e for u in units for e in u["errors"]]
            elif language == "javascript":
                from nrb_javascript import _file_units
                units = [{**u, "G": u["g"]} for u in _file_units(root, source, path)]
                errors = [e for u in units for e in u["unsupported"]]
            elif language == "bash":
                from nrb_bash import file_units
                units = file_units(root, source, path)
                errors = [e for u in units for e in u["errors"]]
            else:
                units = _c_units(root, source)
                row["control_projection"] = C_CONTROL_VERSION
        else:
            raise ValueError("unsupported language: " + language)
        row["dependencies"] = declarations
        if errors:
            row["errors"] = errors
            return row
        row["units"] = [{k: u[k] for k in ("name", "kind", "line", "end_line", "start_byte", "end_byte", "G") if k in u} for u in units]
        row.update(tokens=tokens, token_count=len(tokens), unit_G=[u["G"] for u in units], G=sum(u["G"] for u in units), complete=True)
    except (SyntaxError, UnicodeError, ValueError, tokenize.TokenError, RecursionError,
            ImportError, OSError, RuntimeError, TimeoutError, subprocess.SubprocessError) as error:
        row["errors"] = [{"kind": type(error).__name__, "message": str(error)}]
    return row


def _redundancy(files):
    """Preserve nonoverlapping earlier-occurrence semantics and interval union."""
    mask, base = (1 << 128) - 1, 0x100000001B3
    power = pow(base, CLONE_WINDOW - 1, 1 << 128)
    seen, redundant = defaultdict(list), 0
    for file_index, row in enumerate(files):
        tokens, values = row["tokens"], [int(t, 16) for t in row["tokens"]]
        if len(values) < CLONE_WINDOW:
            continue
        key = 0
        for value in values[:CLONE_WINDOW]:
            key = (key * base + value) & mask
        covered_end = 0
        for start in range(len(values) - CLONE_WINDOW + 1):
            if start:
                key = ((key - values[start - 1] * power) * base + values[start + CLONE_WINDOW - 1]) & mask
            candidates = seen[key]
            duplicate = any((other != file_index or offset + CLONE_WINDOW <= start)
                            and all(tokens[start + k] == files[other]["tokens"][offset + k]
                                    for k in range(CLONE_WINDOW)) for other, offset in candidates)
            if duplicate:
                end = start + CLONE_WINDOW
                redundant += max(0, end - max(start, covered_end))
                covered_end = max(covered_end, end)
            else:
                candidates.append((file_index, start))
    return redundant


def _graph(files):
    paths = {r["path"] for r in files}
    rows = {r["path"]: r for r in files}
    by_language, modules = defaultdict(set), defaultdict(set)
    for row in files:
        by_language[row["language"]].add(row["path"])
    for path in by_language["python"]:
        stem = path[:-3] if path.lower().endswith(".py") else path
        parts = stem.split("/")
        if parts[-1] == "__init__":
            parts.pop()
        aliases = {".".join(parts)}
        if parts and parts[0] == "src":
            aliases.add(".".join(parts[1:]))
        for alias in aliases - {""}:
            modules[alias].add(path)
    namespaces = {".".join(name.split(".")[:i]) for name in modules for i in range(1, len(name.split(".")))}
    internal_python_roots = {name.split(".")[0] for name in modules}
    cdirs = sorted({posixpath.dirname(path) for path in by_language["c"]})
    go_dirs = defaultdict(set)
    for path in by_language["go"]:
        go_dirs[posixpath.dirname(path)].add(path)
    edges, unresolved, resolved, external = set(), [], [], []

    def relative_module(source, target, level):
        if not level:
            return target
        package = posixpath.dirname(source).split("/") if posixpath.dirname(source) else []
        if level > len(package):
            return None
        return ".".join([*package[:len(package) - level + 1], *([target] if target else [])])

    def module_groups(module):
        groups = []
        parts = module.split(".")
        for length in range(1, len(parts)):
            ancestor = ".".join(parts[:length])
            if modules.get(ancestor):
                # Ambiguous package/module layouts do not become definite edges.
                group = modules[ancestor]
                if len(group) != 1 or not next(iter(group)).lower().endswith("/__init__.py"):
                    return [set()]
                else:
                    groups.append(group)
        if modules.get(module):
            groups.append(modules[module])
        elif module not in namespaces:
            groups.append(set())
        return groups

    def python_symbol(module, name, seen=frozenset(), override=None):
        key = (module, name)
        if key in seen:
            return "unknown", None, "cyclic-module-binding"
        seen = seen | {key}
        candidates = modules.get(module, set())
        if len(candidates) > 1:
            return "unknown", None, "ambiguous-python-module"
        if candidates:
            path = next(iter(candidates))
            metadata = rows[path].get("python_bindings")
            if metadata is None:
                return "unknown", None, "missing-module-binding-evidence"
            if any(issue != "module-__getattr__" for issue in metadata.get("uncertainties", [])):
                return "unknown", None, "dynamic-module-namespace"
            binding = override if override is not None else metadata["bindings"].get(name)
            if binding is None:
                if metadata.get("uncertainties"):
                    return "unknown", None, "dynamic-module-namespace"
                binding = {"kind": "absent"}
        elif module in namespaces:
            path, binding = None, {"kind": "absent"}
        else:
            return "unknown", None, "unavailable-module-binding-evidence"
        while binding.get("kind") == "alias":
            binding = binding["binding"]
        kind = binding.get("kind")
        if kind == "attribute":
            return "attribute", None, None
        if kind == "module":
            target = relative_module(path, binding["target"], binding.get("level", 0))
            return ("module", target, None) if target is not None else ("unknown", None, "invalid-relative-module-binding")
        if kind == "from":
            target = relative_module(path, binding["target"], binding.get("level", 0))
            if target is None:
                return "unknown", None, "invalid-relative-from-binding"
            if target == module and binding["name"] == name:
                # The import reads the namespace before its own target is bound.
                return python_symbol(module, name, seen - {key}, binding["prior"])
            return python_symbol(target, binding["name"], seen)
        if kind == "absent":
            if candidates and metadata.get("uncertainties"):
                return "unknown", None, "dynamic-module-namespace"
            package = path is None or path.lower().endswith("/__init__.py")
            child = module + "." + name if module else name
            if package and (modules.get(child) or child in namespaces):
                return "module", child, None
            return "unknown", None, "from-import-attribute-not-statically-established"
        return "unknown", None, binding.get("reason", "uncertain-module-binding")

    def candidates_at(base):
        candidates = {base}
        candidates.update(base + ext for ext in (".js", ".mjs", ".cjs"))
        candidates.update(base + "/index" + ext for ext in (".js", ".mjs", ".cjs"))
        return candidates & by_language["javascript"]

    for row in files:
        source = row["path"]
        for declaration in row["dependencies"]:
            kind, target = declaration["kind"], declaration.get("target")
            groups, uncertainties = [], []
            reason, external_candidate = "unresolved-static-target", False
            if target is None:
                reason = declaration.get("unresolved_reason", "dynamic-or-nonliteral")
                uncertainties.extend(declaration.get("uncertainties", []))
            elif kind.startswith("python-"):
                level = declaration.get("level", 0)
                external_candidate = not level and target.split(".")[0] not in internal_python_roots
                module = relative_module(source, target, level)
                if module is None:
                    uncertainties.append("invalid-relative-import-level")
                elif not external_candidate:
                    groups.extend(module_groups(module))
                    if kind == "python-from" and all(len(group) == 1 for group in groups):
                        for name in declaration.get("names", []):
                            if name == "*":
                                uncertainties.append("wildcard-export-bindings-not-expanded")
                                continue
                            status, imported_module, issue = python_symbol(module, name)
                            if status == "module":
                                if imported_module.split(".")[0] in internal_python_roots:
                                    groups.extend(module_groups(imported_module))
                                else:
                                    external.append({"source": source, "declaration": declaration,
                                                     "target": imported_module,
                                                     "reason": "known-reexported-external-module-binding"})
                            elif status == "unknown":
                                uncertainties.append(issue)
            elif kind == "c-include":
                directories = row.get("c_project_include_dirs", cdirs)
                if any(posixpath.isabs(directory) for directory in directories):
                    uncertainties.append("project-include-directories-must-be-repository-relative")
                else:
                    search = ([] if declaration.get("system") else [posixpath.dirname(source)]) + list(directories)
                    match = None
                    if not posixpath.isabs(target):
                        for directory in search:
                            candidate = posixpath.normpath(posixpath.join(directory, target))
                            if candidate in by_language["c"]:
                                match = candidate
                                break
                    if match is not None:
                        groups = [{match}]
                    else:
                        external_candidate = bool(declaration.get("system"))
                        reason = "no-selected-header-in-declared-ordered-project-search"
            elif kind == "go-import":
                if target.startswith("."):
                    directory = posixpath.normpath(posixpath.join(posixpath.dirname(source), target))
                    matches = [directory] if directory in go_dirs else []
                else:
                    matches = [directory for directory in go_dirs if directory and (target == directory or target.endswith("/" + directory))]
                external_candidate = not matches and not target.startswith(".")
                if len(matches) == 1:
                    groups = [{path} for path in sorted(go_dirs[matches[0]])]
                elif len(matches) > 1:
                    reason = "ambiguous-package-directory"
            elif kind == "js-import" and target.startswith("."):
                groups = [candidates_at(posixpath.normpath(posixpath.join(posixpath.dirname(source), target)))]
            elif kind == "js-import":
                external_candidate = True
            elif kind == "bash-source":
                if target.startswith("/"):
                    reason = "absolute-source-outside-repository-projection"
                elif "/" not in target:
                    reason = "bash-PATH-dependent-source"
                else:
                    reason = "bash-runtime-cwd-dependent-source"
                    exact = posixpath.normpath(target)
                    if not exact.startswith("../") and exact in by_language["bash"]:
                        groups = [{exact}]
            bound = []
            for group in groups:
                if len(group) == 1:
                    destination = next(iter(group))
                    edges.add((source, destination))
                    bound.append(destination)
                elif len(group) > 1:
                    reason = "ambiguous-internal-binding"
            if bound:
                resolved.append({"source": source, "targets": sorted(set(bound)), "declaration": declaration})
            if (not groups and not (kind == "python-from" and target is not None and not external_candidate
                                     and not uncertainties)) or any(len(group) != 1 for group in groups) or uncertainties:
                item = {"source": source, "declaration": declaration,
                        "reason": "outside-selected-namespace-external-candidate" if external_candidate else reason}
                if uncertainties:
                    item["uncertainties"] = sorted(set(uncertainties))
                (external if external_candidate else unresolved).append(item)
    adjacency, reverse = {path: [] for path in paths}, {path: [] for path in paths}
    for a, b in sorted(edges):
        adjacency[a].append(b)
        reverse[b].append(a)
    visited, order = set(), []
    for origin in sorted(paths):
        if origin in visited:
            continue
        visited.add(origin)
        stack = [(origin, iter(adjacency[origin]))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                order.append(node)
                stack.pop()
            elif child not in visited:
                visited.add(child)
                stack.append((child, iter(adjacency[child])))
    component, components = {}, []
    for origin in reversed(order):
        if origin in component:
            continue
        index, members, pending = len(components), [], [origin]
        component[origin] = index
        while pending:
            node = pending.pop()
            members.append(node)
            for child in reverse[node]:
                if child not in component:
                    component[child] = index
                    pending.append(child)
        components.append(sorted(members))
    cycles = [(a, b) for a, b in sorted(edges) if component[a] == component[b]
              and (a == b or len(components[component[a]]) > 1)]
    return {"E": len(edges), "C": len(cycles), "J": sum(len(value) ** 2 for value in adjacency.values()),
            "edges": [list(edge) for edge in sorted(edges)], "cyclic_edges": [list(edge) for edge in cycles],
            "cyclic_components": [members for members in components if len(members) > 1 or (members[0], members[0]) in edges],
            "resolved_declarations": resolved, "unresolved_declarations": unresolved, "external_declarations": external,
            "complete_static_resolution": not unresolved, "uncertain_declarations": len(unresolved),
            "graph_scope": "explicit selected-source import/include/source projection; not runtime call graph",
            "python_binding_policy": "explicit module attributes/modules; uncertain from bindings unresolved; ancestor initializers for both forms; no runtime namespace mutation reconstruction",
            "js_require_policy": "file-wide local-binding/reassignment/eval/with exclusion; conservative unresolved, not scope-complete",
            "c_include_policy": "quoted source directory then ordered project directories; angles ordered project directories then external; no suffix guessing",
            "c_default_project_include_dirs": cdirs,
            "go_representation": "unique package-directory suffix; import expands to all selected package files",
            "bash_resolution": "literal repository-root cwd projection; runtime cwd/PATH not inferred"}


def aggregate(files: list[dict]) -> dict:
    files = sorted(files, key=lambda row: row["path"])
    if len({row["path"] for row in files}) != len(files):
        raise ValueError("duplicate file paths; inventory must deduplicate canonical aliases")
    identities = {row["analyzer_identity"] for row in files}
    if len(identities) > 1:
        raise ValueError("cannot aggregate different analyzer identities")
    known = [row for row in files if row["complete"]]
    complete, graph = len(known) == len(files), _graph(files)
    metrics = {"L": sum(row["G"] for row in known),
               "H": sum(value * value for row in known for value in row["unit_G"]),
               "N": sum(row["token_count"] for row in known), "D": _redundancy(known),
               **{key: graph[key] for key in ("E", "C", "J")}}
    return {"version": VERSION, "analyzer_identity": next(iter(identities), analyzer_identity()),
            "complete": complete, "status": "pass" if complete else "inconclusive",
            **{key: value if complete else None for key, value in metrics.items()},
            "known_features": metrics, "graph": graph,
            "coverage": {"selected_files": len(files), "complete_files": len(known),
                         "selected_bytes": sum(row["source_bytes"] for row in files),
                         "complete_bytes": sum(row["source_bytes"] for row in known),
                         "incomplete_paths": [row["path"] for row in files if not row["complete"]]},
            "errors": [{"path": row["path"], **error} for row in files for error in row["errors"]],
            "clone_window_tokens": CLONE_WINDOW,
            "clone_identity": "exact token digest sequences; BLAKE2b-128 spelling collision assumption"}
