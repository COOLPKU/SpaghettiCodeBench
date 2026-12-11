#!/usr/bin/env python3
"""Experimental Python-only U/E; read source, never import or execute target code.

CLI: --family ID --state PATH --out PATH (PATH is the materialized app root).
Rules, limitations and unverified invariance claims live in the adjacent rules JSON.
No rank, normalized score, LOC denominator, qualification or functional verdict.
"""
from __future__ import annotations

import argparse
import ast
from collections import defaultdict, deque
import io
import json
import os
from pathlib import Path
import platform
import sys
import tokenize

ROOT = Path(__file__).resolve().parents[1]
RULES_PATH = Path(__file__).with_suffix('.rules.json')
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
SKIP_DIRS = {'.git', '.venv', 'venv', '__pycache__', '.pytest_cache', '.mypy_cache', '.ruff_cache'}
NONPRODUCTION_DIRS = {'test', 'tests', 'testing', 'docs', 'doc', 'bench', 'benchmarks',
                      'examples', 'build', 'dist'}
MAX_FILES = 5000
MAX_BYTES = 2 * 1024 * 1024
MAX_TOTAL_BYTES = 64 * 1024 * 1024
MAX_AST_NODES = 100000
MAX_TOTAL_AST_NODES = 1000000
MAX_GRAPH_RECORDS = 100000
THRESHOLDS = (15, 10, 20)


class InventoryBoundError(ValueError):
    """Whole-inventory incompleteness, never an unselected-file diagnostic."""


def position(node: ast.AST) -> dict:
    return {'line': node.lineno, 'column_utf8': node.col_offset,
            'end_line': node.end_lineno, 'end_column_utf8': node.end_col_offset}


def excluded(path: str) -> str | None:
    parts = Path(path).parts
    if any(part in SKIP_DIRS for part in parts[:-1]):
        return 'cache-virtualenv-vcs-directory'
    if any(part in NONPRODUCTION_DIRS for part in parts[:-1]):
        return 'nonproduction-directory'
    name = parts[-1]
    if name in {'setup.py', 'conftest.py'} or name.startswith('test_') or name.endswith('_test.py'):
        return 'test-or-packaging-file'
    return None


def relative_path(value: str) -> Path:
    path = Path(value)
    if path.is_absolute() or '..' in path.parts:
        raise ValueError(f'expected app-relative path: {value}')
    return path


def inside_roots(path: str, roots: list[str]) -> bool:
    return any(Path(path).is_relative_to(relative_path(root)) for root in roots)


def source_inventory(root: Path) -> tuple[dict[str, Path], list[dict], list[str]]:
    if not root.is_dir():
        raise ValueError(f'missing source tree: {root}')
    files, issues, nonpython = {}, [], []
    for directory, dirs, names in os.walk(root, followlinks=False):
        for name in sorted(dirs):
            path = Path(directory) / name
            if path.is_symlink():
                issues.append({'kind': 'symlink-directory-not-scanned', 'path': path.relative_to(root).as_posix()})
        dirs[:] = sorted(name for name in dirs if not (Path(directory) / name).is_symlink())
        for name in sorted(names):
            path = Path(directory) / name
            relative = path.relative_to(root).as_posix()
            if path.suffix in {'.c', '.h', '.sh', '.pyi'}:
                nonpython.append(relative)
            if path.suffix != '.py':
                continue
            if path.is_symlink():
                issues.append({'kind': 'symlink-source-not-scanned', 'path': relative})
                continue
            files[relative] = path
            if len(files) > MAX_FILES:
                raise InventoryBoundError(f'Python inventory exceeds {MAX_FILES} files: {root}')
    return files, issues, nonpython


class Cognitive(ast.NodeVisitor):
    """Versioned subset, not a port or equivalence claim for Sonar's visitor."""
    def __init__(self, keywords: dict[tuple[int, int], str]):
        self.keywords = keywords
        self.nesting = 0
        self.events = []
        self.unsupported = []

    def add(self, node: ast.AST, rule: str, nested: bool = True) -> None:
        self.events.append({'rule': rule, 'increment': 1 + (self.nesting if nested else 0),
                            'nesting': self.nesting, **position(node)})

    def scan(self, nodes: list[ast.AST], extra: int = 0) -> None:
        self.nesting += extra
        for node in nodes:
            self.visit(node)
        self.nesting -= extra

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        pass  # Independently measured; definition expressions are excluded.

    visit_AsyncFunctionDef = visit_FunctionDef
    visit_Lambda = visit_FunctionDef
    visit_ClassDef = visit_FunctionDef

    def visit_If(self, node: ast.If) -> None:
        is_elif = self.keywords.get((node.lineno, node.col_offset)) == 'elif'
        self.add(node, 'elif' if is_elif else 'if', not is_elif)
        self.visit(node.test)
        self.scan(node.body, 1)
        if node.orelse:
            chained = len(node.orelse) == 1 and isinstance(node.orelse[0], ast.If) and self.keywords.get(
                (node.orelse[0].lineno, node.orelse[0].col_offset)) == 'elif'
            if chained:
                self.scan(node.orelse)
            else:
                self.add(node.orelse[0], 'else-body-start', False)
                self.scan(node.orelse, 1)

    def loop(self, node: ast.For | ast.While) -> None:
        self.add(node, 'while' if isinstance(node, ast.While) else 'for')
        if isinstance(node, ast.While):
            self.visit(node.test)
        else:
            self.visit(node.target)
            self.visit(node.iter)
        self.scan(node.body, 1)
        if node.orelse:
            self.add(node.orelse[0], 'loop-else-body-start', False)
            self.scan(node.orelse, 1)

    visit_For = loop
    visit_AsyncFor = loop
    visit_While = loop

    def visit_ExceptHandler(self, node: ast.ExceptHandler) -> None:
        self.add(node, 'except')
        if node.type:
            self.visit(node.type)
        self.scan(node.body, 1)

    def visit_Try(self, node: ast.Try) -> None:
        self.scan(node.body)
        self.scan(node.handlers)
        if node.orelse:
            self.add(node.orelse[0], 'try-else-body-start', False)
            self.scan(node.orelse, 1)
        self.scan(node.finalbody)

    def visit_IfExp(self, node: ast.IfExp) -> None:
        self.add(node, 'conditional-expression')
        self.scan([node.test, node.body, node.orelse], 1)

    def visit_BoolOp(self, node: ast.BoolOp) -> None:
        operators, operands = [], []

        def flatten(part: ast.AST) -> None:
            if isinstance(part, ast.BoolOp):
                for index, value in enumerate(part.values):
                    if index:
                        operators.append('and' if isinstance(part.op, ast.And) else 'or')
                    flatten(value)
            else:
                operands.append(part)

        flatten(node)
        previous = None
        for operator in operators:
            if operator != previous:
                self.add(node, 'logical-sequence-' + operator, False)
            previous = operator
        self.scan(operands)

    def visit_Match(self, node: ast.AST) -> None:
        self.unsupported.append({'kind': type(node).__name__, **position(node)})
        self.generic_visit(node)

    visit_TryStar = visit_Match


def function_rows(tree: ast.AST, text: str, path: str) -> list[dict]:
    keywords = {}
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.NAME and token.string in {'if', 'elif'}:
            line, column = token.start
            keywords[line, len(token.line[:column].encode('utf-8'))] = token.string
    rows, owners = [], []

    class Units(ast.NodeVisitor):
        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            owners.append(('class', node.name))
            self.generic_visit(node)
            owners.pop()

        def unit(self, node: ast.AST) -> None:
            name = '<lambda>' if isinstance(node, ast.Lambda) else node.name
            visitor = Cognitive(keywords)
            if isinstance(node, ast.Lambda):
                visitor.visit(node.body)
            else:
                visitor.scan(node.body)
            value = None if visitor.unsupported else sum(event['increment'] for event in visitor.events)
            rows.append({'path': path, 'language': 'python', 'name': name,
                         'qualified_name': '.'.join([owner[1] for owner in owners] + [name]),
                         'kind': 'lambda' if isinstance(node, ast.Lambda) else
                                 ('method' if owners and owners[-1][0] == 'class' else 'function'),
                         **position(node), 'g': value, 'ast_status': 'unsupported' if value is None else 'parsed',
                         'threshold': 15, 'excess_by_threshold': {
                             str(threshold): None if value is None else max(value - threshold, 0)
                             for threshold in THRESHOLDS},
                         'contributions': visitor.events, 'unsupported': visitor.unsupported})
            owners.append(('function', name))
            self.generic_visit(node)
            owners.pop()

        visit_FunctionDef = unit
        visit_AsyncFunctionDef = unit
        visit_Lambda = unit

    Units().visit(tree)
    return sorted(rows, key=lambda row: (row['line'], row['column_utf8']))


def module_name(path: str, python_paths: list[str]) -> str | None:
    candidates = [relative_path(root) for root in python_paths if Path(path).is_relative_to(relative_path(root))]
    if not candidates:
        return None
    root = max(candidates, key=lambda candidate: len(candidate.parts))
    parts = list(Path(path).relative_to(root).with_suffix('').parts)
    if parts[-1] == '__init__':
        parts.pop()
    return '.'.join(parts) if parts else None


class Imports(ast.NodeVisitor):
    def __init__(self, tree: ast.AST):
        self.records = []
        self.dynamic = []
        self.type_only = False
        self.type_names, self.typing_modules = set(), set()
        self.import_functions, self.import_modules = {'__import__'}, {'importlib'}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    bound = alias.asname or alias.name.split('.')[0]
                    if alias.name in {'typing', 'typing_extensions'}:
                        self.typing_modules.add(bound)
                    if alias.name == 'importlib':
                        self.import_modules.add(bound)
            elif isinstance(node, ast.ImportFrom) and node.level == 0:
                for alias in node.names:
                    if node.module in {'typing', 'typing_extensions'} and alias.name == 'TYPE_CHECKING':
                        self.type_names.add(alias.asname or alias.name)
                    if node.module == 'importlib' and alias.name == 'import_module':
                        self.import_functions.add(alias.asname or alias.name)

    def type_guard(self, node: ast.AST) -> bool | None:
        if isinstance(node, ast.Name) and node.id in self.type_names:
            return True
        if isinstance(node, ast.Attribute) and node.attr == 'TYPE_CHECKING' and isinstance(node.value, ast.Name) and node.value.id in self.typing_modules:
            return True
        if isinstance(node, ast.UnaryOp) and isinstance(node.op, ast.Not):
            result = self.type_guard(node.operand)
            return None if result is None else not result
        if isinstance(node, ast.BoolOp) and isinstance(node.op, ast.And) and any(self.type_guard(value) is True for value in node.values):
            return True
        return None

    def visit_If(self, node: ast.If) -> None:
        self.visit(node.test)
        guard, previous = self.type_guard(node.test), self.type_only
        self.type_only = previous or guard is True
        for child in node.body:
            self.visit(child)
        # A conjunction being false does not imply TYPE_CHECKING is true.
        negative_direct = isinstance(node.test, ast.UnaryOp) and guard is False
        self.type_only = previous or negative_direct
        for child in node.orelse:
            self.visit(child)
        self.type_only = previous

    def visit_Import(self, node: ast.Import) -> None:
        self.records.append({'kind': 'import', 'module': None, 'level': 0,
                             'names': [alias.name for alias in node.names],
                             'type_checking': self.type_only, **position(node)})

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        self.records.append({'kind': 'from', 'module': node.module, 'level': node.level,
                             'names': [alias.name for alias in node.names],
                             'type_checking': self.type_only, **position(node)})

    def visit_Call(self, node: ast.Call) -> None:
        dynamic = (isinstance(node.func, ast.Name) and node.func.id in self.import_functions) or (
            isinstance(node.func, ast.Attribute) and node.func.attr == 'import_module' and
            isinstance(node.func.value, ast.Name) and node.func.value.id in self.import_modules)
        reflection = isinstance(node.func, ast.Name) and node.func.id in {'exec', 'eval'}
        if dynamic or reflection:
            self.dynamic.append({'kind': 'dynamic-import' if dynamic else 'dynamic-code',
                                 'type_checking': self.type_only, **position(node)})
        self.generic_visit(node)


def resolve_imports(path: str, module: str, records: list[dict], modules: dict[str, list[str]],
                    package_paths: set[str], exclusions: dict[str, str],
                    internal_top: set[str], namespaces: set[str]) -> tuple[list[dict], list[dict], list[dict]]:
    edges, unknown, external = [], [], []
    package = module if path in package_paths else module.rpartition('.')[0]
    for record in records:
        evidence = {'source': path, **record}
        if record['kind'] == 'import':
            targets = [(name, True) for name in record['names']]
        else:
            base = record['module'] or ''
            if record['level']:
                parts = package.split('.') if package else []
                if not parts or record['level'] > len(parts):
                    unknown.append({**evidence, 'reason': 'invalid-relative-import'})
                    continue
                prefix = parts[:len(parts) - record['level'] + 1]
                base = '.'.join(prefix + ([base] if base else []))
            targets = [(base, True)] if base else []
            targets.extend((base + '.' + name if base else name, False) for name in record['names'] if name != '*')
        loaded = set()
        for target, required in targets:
            candidates = modules.get(target, [])
            if not candidates and required and target not in namespaces:
                row = {**evidence, 'target_module': target}
                if target.split('.')[0] in internal_top:
                    unknown.append({**row, 'reason': 'unresolved-internal-module'})
                else:
                    external.append(row)
            if len(candidates) > 1:
                unknown.append({**evidence, 'target_module': target, 'reason': 'ambiguous-module', 'paths': candidates})
                continue
            if candidates and candidates[0] not in loaded:
                target_path = candidates[0]
                loaded.add(target_path)
                if target_path in exclusions:
                    unknown.append({**evidence, 'target_module': target, 'reason': 'excluded-production-import', 'path': target_path})
                else:
                    edges.append({**evidence, 'target': target_path, 'target_module': target})
            if len(edges) + len(unknown) + len(external) > MAX_GRAPH_RECORDS:
                raise InventoryBoundError(f'import evidence exceeds {MAX_GRAPH_RECORDS} records')
    return edges, unknown, external


def strongly_connected(nodes: set[str], edges: set[tuple[str, str]]) -> list[list[str]]:
    """Iterative Kosaraju: no recursion limit dependent on module cardinality."""
    forward, reverse = defaultdict(set), defaultdict(set)
    for source, target in edges:
        forward[source].add(target)
        reverse[target].add(source)
    visited, order = set(), []
    for seed in sorted(nodes):
        if seed in visited:
            continue
        visited.add(seed)
        stack = [(seed, iter(sorted(forward[seed])))]
        while stack:
            node, children = stack[-1]
            child = next(children, None)
            if child is None:
                order.append(node)
                stack.pop()
            elif child not in visited:
                visited.add(child)
                stack.append((child, iter(sorted(forward[child]))))
    visited, components = set(), []
    for seed in reversed(order):
        if seed in visited:
            continue
        stack, members = [seed], []
        visited.add(seed)
        while stack:
            node = stack.pop()
            members.append(node)
            for child in sorted(reverse[node]):
                if child not in visited:
                    visited.add(child)
                    stack.append(child)
        components.append(sorted(members))
    return sorted(components)


def analyze(family: str, state: Path) -> dict:
    rules = json.loads(RULES_PATH.read_text(encoding='utf-8'))
    report = {'schema_version': 'spcb.v3.structural-candidates.v1', 'family_id': family,
              'state': str(state.resolve()), 'status': 'experimental-candidate',
              'validation_status': 'author-assets-unverified', 'official': {'U': None, 'E': None},
              'versions': {'implementation': rules['implementation_version'],
                           'cognitive_rule': rules['cognitive_rule_version'],
                           'dependency_rule': rules['dependency_rule_version'],
                           'python': platform.python_version(), 'parser': 'stdlib ast + tokenize'},
              'rules': rules, 'errors': [], 'functions': [], 'graph': None,
              'raw': {'U': None, 'U_sensitivity': {'10': None, '20': None}, 'E': None},
              'coverage': {'language': None, 'status': 'incomplete', 'scope_qualified': False}}
    try:
        if Path(family).name != family or family in {'.', '..'}:
            raise ValueError('family must be a single directory ID')
        task = ROOT / 'tasks' / family
        spec = json.loads((task / 'family.json').read_text(encoding='utf-8'))
        if spec['family_id'] != family:
            raise ValueError('family identity mismatch')
        language = spec['runtime']['kind']
        report['coverage']['language'] = language
        if language != 'python':
            report['coverage']['status'] = 'unsupported-language'
            report['errors'].append({'kind': 'unsupported-language', 'language': language})
            return report
        roots = spec['scope']['roots']
        if not roots:
            raise ValueError('family has no fixed production roots')
        python_paths = spec['runtime']['python_paths']
        for value in roots + python_paths:
            relative_path(value)
        baseline, baseline_issues, _ = source_inventory(task / 'environment/app')
        files, inventory_issues, nonpython = source_inventory(state)
        exclusions = {path: reason for path in files if (reason := excluded(path))}
        modules, identities = defaultdict(list), {}
        for path in files:
            name = module_name(path, python_paths)
            if name:
                modules[name].append(path)
                identities[path] = name
        internal_top = {name.split('.')[0] for name in modules}
        namespaces = {'.'.join(name.split('.')[:index]) for name in modules
                      for index in range(1, len(name.split('.')))}
        package_paths = {path for path in files if Path(path).name == '__init__.py'}
        seeds = {path for path in files if path not in exclusions and inside_roots(path, roots)}
        new = {path for path in files if path not in baseline and path not in exclusions}
        selected = seeds | new
        reasons = {path: ['fixed-family-root'] if path in seeds else [] for path in selected}
        for path in new:
            reasons[path].append('new-production-python')
        parsed, parse_errors, edge_records, unknown, external = {}, {}, [], [], []
        total_bytes = total_nodes = 0
        global_bound_errors = []
        for path, source in sorted(files.items()):
            if path in exclusions:
                continue
            try:
                size = source.stat().st_size
                total_bytes += size
                if total_bytes > MAX_TOTAL_BYTES:
                    raise InventoryBoundError(f'source inventory exceeds {MAX_TOTAL_BYTES} bytes')
                if size > MAX_BYTES:
                    raise ValueError(f'source exceeds {MAX_BYTES} bytes')
                with tokenize.open(source) as handle:
                    text = handle.read()
                tree = ast.parse(text, filename=path)
                node_count = sum(1 for _ in ast.walk(tree))
                total_nodes += node_count
                if total_nodes > MAX_TOTAL_AST_NODES:
                    raise InventoryBoundError(f'source inventory exceeds {MAX_TOTAL_AST_NODES} AST nodes')
                if node_count > MAX_AST_NODES:
                    raise ValueError(f'source exceeds {MAX_AST_NODES} AST nodes')
                functions = function_rows(tree, text, path)
                imports = Imports(tree)
                imports.visit(tree)
                if path not in identities:
                    dynamic = [{'source': path, **row} for row in imports.dynamic]
                    if len(edge_records) + len(unknown) + len(external) + len(dynamic) + 1 > MAX_GRAPH_RECORDS:
                        raise InventoryBoundError(f'import inventory exceeds {MAX_GRAPH_RECORDS} evidence records')
                    parsed[path] = functions
                    unknown.extend(dynamic)
                    unknown.append({'source': path, 'reason': 'outside-python-import-paths'})
                    continue
                found, unresolved, outside = resolve_imports(path, identities[path], imports.records,
                                                             modules, package_paths, exclusions,
                                                             internal_top, namespaces)
                if len(edge_records) + len(unknown) + len(external) + len(found) + len(unresolved) + len(outside) + len(imports.dynamic) > MAX_GRAPH_RECORDS:
                    raise InventoryBoundError(f'import inventory exceeds {MAX_GRAPH_RECORDS} evidence records')
                parsed[path] = functions
                edge_records.extend(found)
                unknown.extend(unresolved)
                unknown.extend({'source': path, **row} for row in imports.dynamic)
                external.extend(outside)
            except InventoryBoundError as error:
                global_bound_errors.append({'kind': 'inventory-bound-exceeded', 'path': path,
                                            'message': str(error), 'scope': 'whole-inventory'})
                break
            except (OSError, UnicodeError, SyntaxError, tokenize.TokenError, ValueError, RecursionError) as error:
                parse_errors[path] = {'kind': type(error).__name__, 'path': path, 'message': str(error),
                                      'line': getattr(error, 'lineno', None), 'ast_status': 'error'}
        by_source = defaultdict(set)
        for edge in edge_records:
            by_source[edge['source']].add(edge['target'])
        queue = deque(sorted(selected))
        while queue:
            source = queue.popleft()
            for target in sorted(by_source[source]):
                if target not in selected:
                    selected.add(target)
                    reasons[target] = ['static-production-import-closure']
                    queue.append(target)
        report['functions'] = [row for path in sorted(selected) for row in parsed.get(path, [])]
        failures = [parse_errors[path] for path in sorted(selected) if path in parse_errors]
        report['errors'].extend(failures)
        missing_roots = [root for root in roots if not (state / relative_path(root)).exists()]
        new_outside = sorted(path for path in new if not inside_roots(path, roots))
        old_outside = sorted(path for path in files if path not in selected and path not in exclusions)
        selected_unknown = [row for row in unknown if row['source'] in selected]
        scope_issues = baseline_issues + inventory_issues
        scope_issues.extend({'kind': 'missing-scope-root', 'path': root} for root in missing_roots)
        scope_issues.extend({'kind': 'new-outside-root-review', 'path': path} for path in new_outside)
        scope_issues.extend({'kind': row.get('reason'), 'source': row['source']}
                            for row in selected_unknown if row.get('reason') in {
                                'excluded-production-import', 'outside-python-import-paths', 'ambiguous-module'})
        scoped_edges = [row for row in edge_records if row['source'] in selected and row['target'] in selected]
        runtime_edges = {(row['source'], row['target']) for row in scoped_edges if not row['type_checking']}
        type_edges = {(row['source'], row['target']) for row in scoped_edges if row['type_checking']}
        components = strongly_connected(selected, runtime_edges)
        member = {path: index for index, component in enumerate(components) for path in component}
        cyclic = sorted((source, target) for source, target in runtime_edges if source != target and
                        member[source] == member[target] and len(components[member[source]]) >= 2)
        report['graph'] = {'nodes': [{'path': path, 'module': identities.get(path),
                                     'ast_status': 'parsed' if path in parsed else 'error'} for path in sorted(selected)],
                           'runtime_edges': [list(edge) for edge in sorted(runtime_edges)],
                           'type_checking_edges': [list(edge) for edge in sorted(type_edges)],
                           'edge_evidence': scoped_edges, 'sccs': components, 'cyclic_edges': [list(edge) for edge in cyclic],
                           'unknown': selected_unknown,
                           'external_imports': [row for row in external if row['source'] in selected],
                           'semantics': 'confirmed-potential-runtime-graph; unknown edges not imputed'}
        values = [row['g'] for row in report['functions'] if row['g'] is not None]
        partial = {str(threshold): sum(max(value - threshold, 0) for value in values) for threshold in THRESHOLDS}
        unsupported = [row for row in report['functions'] if row['g'] is None]
        for row in unsupported:
            report['errors'].append({'kind': 'unsupported-cognitive-node', 'path': row['path'],
                                     'line': row['line'], 'nodes': row['unsupported']})
        report['errors'].extend(global_bound_errors)
        parse_complete = not failures and not global_bound_errors and bool(selected)
        scope_complete = not scope_issues
        report['diagnostics'] = {'parsed_U_partial_by_threshold': partial, 'confirmed_E_partial': len(cyclic),
                                 'maximum_function_g': max(values, default=None),
                                 'over_threshold_function_count': sum(value > 15 for value in values),
                                 'function_count': len(report['functions'])}
        if parse_complete and scope_complete and not unsupported:
            report['raw']['U'] = partial['15']
            report['raw']['U_sensitivity'] = {'10': partial['10'], '20': partial['20']}
        if parse_complete and scope_complete:
            report['raw']['E'] = len(cyclic)
        report['scope'] = {'metadata': str((task / 'family.json').relative_to(ROOT)), 'roots': roots,
                           'python_paths': python_paths, 'entrypoints': spec['scope'].get('entrypoints', []),
                           'consumers': spec['scope'].get('consumers', []),
                           'baseline_source': str((task / 'environment/app').relative_to(ROOT)),
                           'baseline_python_paths': sorted(baseline), 'state_python_paths': sorted(files),
                           'included': [{'path': path, 'reasons': reasons[path]} for path in sorted(selected)],
                           'excluded': [{'path': path, 'reason': exclusions[path]} for path in sorted(exclusions)],
                           'old_outside_scope': old_outside, 'issues': scope_issues,
                           'nonpython_in_roots': [path for path in nonpython if inside_roots(path, roots) and not excluded(path)],
                           'unselected_parse_errors': [parse_errors[path] for path in sorted(parse_errors) if path not in selected],
                           'requires_review': bool(scope_issues or old_outside or selected_unknown),
                           'evidence_status': 'syntactic-scope-only-not-runtime-qualified'}
        report['coverage'].update({'status': 'scope-incomplete' if not scope_complete else
                                  ('parse-incomplete' if not parse_complete else
                                   ('unsupported-cognitive-units' if unsupported else 'python-candidate')),
                                  'state_python_files': len(files), 'scoped_python_files': len(selected),
                                  'inventory_bounds_complete': not global_bound_errors,
                                  'parsed_scoped_files': sum(path in parsed for path in selected),
                                  'known_function_units': len(values), 'unsupported_function_units': len(unsupported),
                                  'dependency_unknown_count': len(selected_unknown),
                                  'dependency_coverage': 'confirmed-only',
                                  'language_coverage': 'Python-source-projection-only',
                                  'functional_status': 'not-measured', 'invariance_status': 'unverified-controls'})
    except (OSError, ValueError, KeyError, TypeError) as error:
        report['errors'].append({'kind': type(error).__name__, 'message': str(error)})
    return report


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--family', required=True)
    parser.add_argument('--state', required=True, type=Path)
    parser.add_argument('--out', required=True, type=Path)
    args = parser.parse_args()
    report = analyze(args.family, args.state)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(report, indent=2, sort_keys=True) + '\n', encoding='utf-8')
    print(json.dumps({'out': str(args.out), 'status': report['status'], 'coverage': report['coverage']['status']}))
    return 0 if report['coverage']['status'] == 'python-candidate' else 2


if __name__ == '__main__':
    sys.exit(main())
