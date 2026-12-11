"""Complementary Python creation-context evidence; never execute target source."""
from __future__ import annotations

import ast
import io
from pathlib import Path
import tokenize

from structural_candidates import Cognitive, module_name, position, relative_path, strongly_connected


class CreationCognitive(Cognitive):
    """The frozen cognitive rules, with definition-time expression boundaries."""

    def __init__(self, keywords: dict[tuple[int, int], str]):
        super().__init__(keywords)
        self.definition_evaluations = []
        self.annotations = []
        self.skipped = []
        self.expression_context = None

    def add(self, node: ast.AST, rule: str, nested: bool = True) -> None:
        super().add(node, rule, nested)
        if self.expression_context is not None:
            self.events[-1]['definition_context'] = self.expression_context

    def expression(self, expression: ast.AST, role: str, definition: ast.AST) -> None:
        context = {'role': role, 'definition': position(definition)}
        self.definition_evaluations.append({**context, 'expression': position(expression)})
        previous = self.expression_context
        self.expression_context = context
        self.visit(expression)
        self.expression_context = previous

    def annotation(self, expression: ast.AST, role: str, definition: ast.AST) -> None:
        self.annotations.append({'role': role, 'definition': position(definition),
                                 'expression': position(expression),
                                 'status': 'unresolved-version-and-future-annotation-semantics',
                                 'counted': False})

    def defaults(self, node: ast.AST) -> None:
        for expression in node.args.defaults:
            self.expression(expression, 'positional-default', node)
        for expression in node.args.kw_defaults:
            if expression is not None:
                self.expression(expression, 'keyword-only-default', node)

    def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
        for expression in node.decorator_list:
            self.expression(expression, 'function-decorator', node)
        self.defaults(node)
        arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        arguments.extend(argument for argument in (node.args.vararg, node.args.kwarg) if argument is not None)
        for argument in arguments:
            if argument.annotation is not None:
                self.annotation(argument.annotation, 'parameter-annotation', node)
        if node.returns is not None:
            self.annotation(node.returns, 'return-annotation', node)
        for parameter in getattr(node, 'type_params', []):
            self.annotation(parameter, 'type-parameter', node)
        self.skipped.append({'kind': 'function-body', 'name': node.name,
                             'reason': 'deferred-body-outside-creation-unit', **position(node)})

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node: ast.Lambda) -> None:
        self.defaults(node)
        self.skipped.append({'kind': 'lambda-body', 'reason': 'deferred-body-outside-creation-unit',
                             **position(node.body)})

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for expression in node.decorator_list:
            self.expression(expression, 'class-decorator', node)
        for expression in node.bases:
            self.expression(expression, 'class-base', node)
        for keyword in node.keywords:
            self.expression(keyword.value, 'class-keyword', node)
        for parameter in getattr(node, 'type_params', []):
            self.annotation(parameter, 'type-parameter', node)
        self.skipped.append({'kind': 'class-body', 'name': node.name,
                             'reason': 'separate-class-creation-unit', **position(node)})

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        self.annotation(node.annotation, 'variable-annotation', node)
        self.visit(node.target)
        if node.value is not None:
            self.visit(node.value)

    def visit_TypeAlias(self, node: ast.AST) -> None:
        self.annotation(node.value, 'type-alias-value', node)
        for parameter in getattr(node, 'type_params', []):
            self.annotation(parameter, 'type-parameter', node)


def _creation_units(tree: ast.Module, text: str, path: str) -> list[dict]:
    keywords = {}
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.NAME and token.string in {'if', 'elif'}:
            line, column = token.start
            keywords[line, len(token.line[:column].encode('utf-8'))] = token.string
    lines = text.splitlines()
    module_position = {'line': 1, 'column_utf8': 0, 'end_line': max(1, len(lines)),
                       'end_column_utf8': len(lines[-1].encode('utf-8')) if lines else 0}
    rows = []
    owners = []

    def unit(node: ast.AST, name: str, kind: str, deferred: bool) -> dict:
        location = module_position if kind == 'module' else position(node)
        qualified = '.'.join([owner['name'] for owner in owners] + [name])
        identifier = f"{path}::{qualified}@{location['line']}:{location['column_utf8']}"
        visitor = CreationCognitive(keywords)
        visitor.scan(node.body)
        row = {'unit_id': identifier, 'path': path, 'language': 'python', 'kind': kind,
               'name': name, 'qualified_name': qualified, **location,
               'creation_context': 'deferred-function-context' if deferred else 'module-creation-context',
               'module_import_time': False if deferred else 'potential-not-proven',
               'initial_nesting': 0,
               'cognitive_value': None if visitor.unsupported else
                   sum(event['increment'] for event in visitor.events),
               'ast_status': 'unsupported' if visitor.unsupported else 'parsed',
               'contributions': visitor.events, 'unsupported': visitor.unsupported,
               'definition_evaluations': visitor.definition_evaluations,
               'annotations': visitor.annotations, 'skipped': visitor.skipped}
        rows.append(row)
        return row

    module_row = unit(tree, '<module>', 'module', False)

    class Units(ast.NodeVisitor):
        def visit_ClassDef(self, node: ast.ClassDef) -> None:
            deferred = any(owner['kind'] == 'function' for owner in owners)
            row = unit(node, node.name, 'class', deferred)
            enclosing = owners[-1] if owners else {
                'kind': 'module', 'unit_id': module_row['unit_id']}
            row['header_context'] = {
                'kind': enclosing['kind'], 'owner': enclosing['unit_id'],
                'counted_in': enclosing['unit_id'] if enclosing['kind'] != 'function' else None}
            if enclosing['kind'] == 'function':
                # Retain syntax omitted from frozen function-body units without pretending
                # it is part of module/class creation, or inventing its outer nesting.
                header = CreationCognitive(keywords)
                header.visit_ClassDef(node)
                row['deferred_header_expressions'] = header.definition_evaluations
                row['deferred_header_annotations'] = header.annotations
                row['header_context']['status'] = 'deferred-enclosing-function-not-measured'
            for expression in [*node.decorator_list, *node.bases,
                               *(keyword.value for keyword in node.keywords)]:
                self.visit(expression)
            owners.append({'name': node.name, 'kind': 'class', 'unit_id': row['unit_id']})
            for child in node.body:
                self.visit(child)
            owners.pop()

        def visit_FunctionDef(self, node: ast.FunctionDef) -> None:
            for expression in [*node.decorator_list, *node.args.defaults,
                               *(value for value in node.args.kw_defaults if value is not None)]:
                self.visit(expression)
            qualified = '.'.join([owner['name'] for owner in owners] + [node.name])
            owners.append({'name': node.name, 'kind': 'function',
                           'unit_id': f'{path}::{qualified}@{node.lineno}:{node.col_offset}'})
            for child in node.body:
                self.visit(child)
            owners.pop()

        visit_AsyncFunctionDef = visit_FunctionDef

    Units().visit(tree)
    return rows


def _package_initialization_view(report: dict) -> dict:
    graph = report.get('graph') or {}
    scope = report.get('scope') or {}
    nodes = {row['path']: {**row, 'scope': 'included'} for row in graph.get('nodes', [])}
    inventory = set(scope.get('state_python_paths', []))
    python_paths = scope.get('python_paths', [])
    source_edges = []
    implied_edges = []
    type_evidence = []
    supplemental_unknown = []
    namespace_conditions = []
    seen_conditions = set()
    for record in graph.get('edge_evidence', []):
        if record.get('type_checking'):
            type_evidence.append(dict(record))
            continue
        source_edges.append({**record, 'relation': 'source-import', 'implied': False})
        source, target = record['source'], record['target']
        target_module = record['target_module']
        roots = [relative_path(root) for root in python_paths
                 if Path(target).is_relative_to(relative_path(root))]
        if not roots:
            supplemental_unknown.append({
                'reason': 'target-outside-python-import-paths', 'source_edge': dict(record)})
            continue
        root = max(roots, key=lambda candidate: len(candidate.parts))
        if module_name(target, python_paths) != target_module:
            supplemental_unknown.append({
                'reason': 'target-module-path-identity-mismatch', 'source_edge': dict(record)})
            continue
        parts = target_module.split('.')
        for length in range(1, len(parts)):
            package = '.'.join(parts[:length])
            initializer = (root.joinpath(*parts[:length]) / '__init__.py').as_posix()
            evidence = {'package': package, 'initializer': initializer, 'source_edge': dict(record)}
            if initializer not in nodes:
                condition_key = (source, target, initializer, record.get('line'), record.get('column_utf8'))
                if condition_key in seen_conditions:
                    continue
                seen_conditions.add(condition_key)
                if initializer in inventory:
                    supplemental_unknown.append({
                        **evidence, 'reason': 'initializer-outside-selected-scope',
                        'condition': 'package-initialization-dependency-unresolved-in-view'})
                elif report.get('coverage', {}).get('inventory_bounds_complete') is not True:
                    supplemental_unknown.append({
                        **evidence, 'reason': 'initializer-inventory-incomplete',
                        'condition': 'initializer-presence-unknown'})
                else:
                    namespace_conditions.append({
                        **evidence, 'status': 'no-python-initializer-in-state-inventory',
                        'condition': 'namespace-package-compatible-no-initializer-edge-imputed'})
                continue
            nodes[initializer]['package_initializer'] = True
            for importer, relation in (
                (source, 'importer-requires-package-initializer'),
                (target, 'module-requires-parent-initializer'),
            ):
                implied_edges.append({
                    'source': importer, 'target': initializer, 'relation': relation,
                    'implied': True, **evidence,
                    'semantics': 'potential-package-context-dependency-not-load-order'})
    potential = {(row['source'], row['target']) for row in source_edges + implied_edges}
    components = strongly_connected(set(nodes), potential)
    membership = {path: index for index, component in enumerate(components) for path in component}
    scc_evidence = [{
        'members': component, 'source_edges': [], 'implied_edges': [],
        'potential_dependency_cycle': len(component) > 1 or
            any((member, member) in potential for member in component),
        'interpretation': 'syntactic-potential-dependency-scc-not-actual-execution-cycle',
    } for component in components]
    for field, records in (('source_edges', source_edges), ('implied_edges', implied_edges)):
        for record in records:
            index = membership[record['source']]
            if index == membership[record['target']]:
                scc_evidence[index][field].append(record)
    unknown = [dict(row) for row in graph.get('unknown', [])]
    unknown.extend(supplemental_unknown)
    available = report.get('graph') is not None
    return {
        'status': 'unavailable' if not available else
            ('partial-unresolved' if unknown else 'syntactic-potential-view'),
        'nodes': [nodes[path] for path in sorted(nodes)],
        'runtime_edges': [list(edge) for edge in sorted(potential)],
        'source_edges': source_edges, 'implied_edges': implied_edges,
        'type_checking_edges': graph.get('type_checking_edges', []),
        'type_checking_evidence': type_evidence,
        'sccs': components, 'scc_evidence': scc_evidence,
        'unknown': unknown, 'supplemental_unknown': supplemental_unknown,
        'namespace_conditions': namespace_conditions,
        'external_imports': graph.get('external_imports', []),
        'semantics': 'importer-to-dependency; original imports plus tagged implicit package-context dependencies',
        'limits': [
            'Only confirmed source import records are supplemented; TYPE_CHECKING records are excluded.',
            'Only selected Python initializers become resolved graph nodes; others remain unresolved conditions.',
            'Missing Python initializers are namespace-compatible, not proof of namespace or loader behavior.',
            'Initializer dependencies do not prove execution or load order; cached and reentrant imports may use partially initialized packages.',
            'An implied SCC, including package initializer/submodule feedback, is not evidence of an actual execution cycle.',
            'Original runtime_edges and frozen E are unchanged; dynamic, ambiguous and external imports remain unknown or external.',
        ],
    }


def source_context(state: Path, report: dict) -> dict:
    """Read only state-specific selected Python files and supplement frozen evidence."""
    coverage = report.get('coverage', {})
    scope = report.get('scope') or {}
    result = {
        'status': 'unavailable', 'units': [], 'errors': [], 'unsupported': [],
        'skipped': [], 'scope_status': coverage.get('status'),
        'package_initialization_view': _package_initialization_view(report),
        'limits': [
            'Module and class creation units are separate local cognitive values, never added to frozen function g or U.',
            'Each unit starts at nesting zero; class headers belong to the enclosing context, not its class body.',
            'Function/lambda bodies are deferred; their defaults and function decorators belong to the enclosing creation context.',
            'Classes inside functions are deferred and not asserted to run at module import; headers in an unmeasured enclosing function are retained as syntax only.',
            'Annotations/type parameters/type aliases are retained separately; version, future flags and lazy evaluation are not resolved.',
            'Creation-context branches describe potential syntax, not reachability, actual execution, decorator calls or metaclass behavior.',
            'The frozen Cognitive subset is reused, not a Sonar equivalence claim; Match/TryStar invalidate only their local unit while events remain available.',
            'Only selected Python source is read; no target import/execution and no cross-language zero-success claim.',
        ],
    }
    if coverage.get('language') != 'python':
        result['status'] = 'unsupported-language' if coverage.get('language') else 'unavailable'
        result['skipped'].append({'kind': 'unsupported-or-unknown-language',
                                  'language': coverage.get('language')})
        result['errors'] = [dict(error) for error in report.get('errors', [])]
        return result
    if not scope.get('included'):
        result['errors'] = [dict(error) for error in report.get('errors', [])]
        result['skipped'].append({'kind': 'no-selected-python-scope'})
        return result
    prior_errors = {error.get('path'): error for error in report.get('errors', [])
                    if error.get('ast_status') == 'error' or
                    error.get('kind') == 'inventory-bound-exceeded'}
    for entry in scope['included']:
        path = entry['path']
        if path in prior_errors:
            result['errors'].append(dict(prior_errors[path]))
            continue
        if Path(path).suffix != '.py':
            result['skipped'].append({'kind': 'non-python-source', 'path': path})
            continue
        try:
            source = state / relative_path(path)
            if source.is_symlink() or not source.resolve().is_relative_to(state.resolve()):
                raise ValueError('selected source is a symlink or outside the state root')
            with tokenize.open(source) as handle:
                text = handle.read()
            tree = ast.parse(text, filename=path)
            result['units'].extend(_creation_units(tree, text, path))
        except (OSError, UnicodeError, SyntaxError, tokenize.TokenError, ValueError, RecursionError) as error:
            result['errors'].append({
                'kind': type(error).__name__, 'path': path, 'message': str(error),
                'line': getattr(error, 'lineno', None), 'ast_status': 'error'})
    result['skipped'].extend({'kind': 'non-python-source', 'path': path}
                             for path in scope.get('nonpython_in_roots', []))
    result['unsupported'] = [
        {'path': row['path'], 'unit_id': row['unit_id'], 'nodes': row['unsupported']}
        for row in result['units'] if row['unsupported']]
    result['status'] = (
        'parse-incomplete' if result['errors'] else
        'unsupported-local-units' if result['unsupported'] else
        'partial-language-coverage' if result['skipped'] else
        'scope-incomplete' if coverage.get('status') in {'scope-incomplete', 'parse-incomplete'} else
        'python-source-context' if result['units'] else 'unavailable')
    return result
