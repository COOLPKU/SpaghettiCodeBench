"""Bounded source-only Python symbol graph for the experimental numeric score.

Edges are syntactically proved named-call relationships, not a runtime call graph.
Unknown object dispatch remains evidence, never an assumed external zero edge.
"""
from __future__ import annotations

import ast
import builtins
from dataclasses import dataclass, field
import io
from pathlib import Path
import tokenize

from structural_candidates import (
    MAX_AST_NODES, MAX_BYTES, MAX_FILES, MAX_GRAPH_RECORDS,
    MAX_TOTAL_AST_NODES, MAX_TOTAL_BYTES, module_name, relative_path,
)

MAX_DEPTH = 200
FUNCTIONS = (ast.FunctionDef, ast.AsyncFunctionDef, ast.Lambda)
CONTROL = (ast.If, ast.For, ast.AsyncFor, ast.While, ast.Try, ast.With,
           ast.AsyncWith, ast.Match)
if hasattr(ast, 'TryStar'):
    CONTROL += (ast.TryStar,)


@dataclass
class Binding:
    kind: str
    value: object
    node: ast.AST
    conditional: bool = False
    module_path: str | None = None


@dataclass
class Scope:
    node: ast.AST
    parent: Scope | None
    row: dict
    bindings: dict[str, list[Binding]] = field(default_factory=dict)
    globals: set[str] = field(default_factory=set)
    nonlocals: set[str] = field(default_factory=set)
    wildcard: bool = False


def _directives(body: list[ast.AST]) -> tuple[set[str], set[str]]:
    global_names, nonlocal_names = set(), set()
    pending = list(body)
    while pending:
        node = pending.pop()
        if isinstance(node, ast.Global):
            global_names.update(node.names)
        elif isinstance(node, ast.Nonlocal):
            nonlocal_names.update(node.names)
        elif not isinstance(node, (*FUNCTIONS, ast.ClassDef)):
            pending.extend(ast.iter_child_nodes(node))
    return global_names, nonlocal_names


def _chain(node: ast.AST) -> list[str] | None:
    parts = []
    while isinstance(node, ast.Attribute):
        parts.append(node.attr)
        node = node.value
    if not isinstance(node, ast.Name):
        return None
    return [node.id, *reversed(parts)]


def _meaningful(node: ast.AST) -> bool:
    return (isinstance(node, ast.stmt)
            and not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef,
                                      ast.Pass, ast.Global, ast.Nonlocal))
            and not (isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant))
            and not (isinstance(node, ast.AnnAssign) and node.value is None))


class _Graph:
    def __init__(self, modules: dict[str, list[str]], resolve_relationships: bool = True):
        self.resolve_relationships = resolve_relationships
        self.modules = modules
        self.module_scopes: dict[str, Scope] = {}
        self.nodes: list[dict] = []
        self.calls: list[tuple[Scope, ast.Call]] = []
        self.creation_edges: list[dict] = []
        self.attribute_writes: list[tuple[Scope, list[str]]] = []
        self.mutated_attributes: set[tuple[int, str]] = set()
        self.namespace_modules = {'.'.join(name.split('.')[:index])
                                  for name in modules for index in range(1, len(name.split('.')) + 1)}
        self.internal_roots = {name.split('.')[0] for name in self.namespace_modules}
        self.module_by_path = {path: name for name, paths in modules.items() for path in paths}

    def _bound(self) -> None:
        if len(self.nodes) + len(self.calls) + len(self.creation_edges) + len(self.attribute_writes) > MAX_GRAPH_RECORDS:
            raise ValueError(f'graph records exceed {MAX_GRAPH_RECORDS}')

    def scope(self, node: ast.AST, parent: Scope | None, path: str,
              text: str | None = None) -> Scope:
        if parent is None:
            name, kind, line, column = '<module>', 'module', 1, 0
            end_line = max(1, len((text or '').splitlines()))
            qualified = name
        else:
            name = '<lambda>' if isinstance(node, ast.Lambda) else node.name
            kind = ('class' if isinstance(node, ast.ClassDef) else
                    'lambda' if isinstance(node, ast.Lambda) else
                    'method' if isinstance(parent.node, ast.ClassDef) else 'function')
            line, column, end_line = node.lineno, node.col_offset, node.end_lineno
            prefix = '' if parent.row['kind'] == 'module' else parent.row['qualified_name'] + '.'
            qualified = prefix + name
        identifier = f'{path}::{qualified}@{line}:{column}'
        enclosing = parent
        deferred = False
        while enclosing is not None:
            deferred |= isinstance(enclosing.node, FUNCTIONS)
            enclosing = enclosing.parent
        row = {'id': identifier, 'path': path, 'qualified_name': qualified,
               'kind': kind, 'line': line, 'column_utf8': column,
               'end_line': end_line, 'statement_weight': 0,
               'creation_context': 'deferred-function-context' if deferred else 'module-creation-context'}
        if parent is not None:
            row['enclosing_id'] = parent.row['id']
        result = Scope(node, parent, row)
        if self.resolve_relationships and not isinstance(node, ast.Lambda):
            result.globals, result.nonlocals = _directives(node.body)
        self.nodes.append(row)
        self._bound()
        return result

    def bind(self, scope: Scope, name: str, binding: Binding) -> None:
        if not self.resolve_relationships:
            return
        if name in scope.globals:
            while scope.parent is not None:
                scope = scope.parent
            binding = Binding('unknown', 'global-write', binding.node, True)
        elif name in scope.nonlocals:
            scope = scope.parent
            while scope is not None and not isinstance(scope.node, FUNCTIONS):
                scope = scope.parent
            if scope is None:
                return
            binding = Binding('unknown', 'nonlocal-write', binding.node, True)
        scope.bindings.setdefault(name, []).append(binding)

    def headers(self, node: ast.AST, scope: Scope, conditional: bool) -> None:
        for expression in getattr(node, 'decorator_list', []):
            self.scan(expression, scope, conditional)
            if self.resolve_relationships:
                application = ast.copy_location(ast.Call(func=expression, args=[], keywords=[]), expression)
                application.relationship = 'decorator-application'
                self.calls.append((scope, application))
                self._bound()
        if isinstance(node, FUNCTIONS):
            for expression in [*node.args.defaults, *node.args.kw_defaults]:
                if expression is not None:
                    self.scan(expression, scope, conditional)
        else:
            for expression in [*node.bases, *(keyword.value for keyword in node.keywords)]:
                self.scan(expression, scope, conditional)

    def scan(self, node: ast.AST, scope: Scope, conditional: bool = False) -> None:
        if _meaningful(node):
            scope.row['statement_weight'] += 1
        if isinstance(node, (*FUNCTIONS, ast.ClassDef)):
            self.headers(node, scope, conditional)
            child = self.scope(node, scope, scope.row['path'])
            if self.resolve_relationships and isinstance(node, ast.ClassDef):
                self.creation_edges.append({
                    'source': scope.row['id'], 'target': child.row['id'],
                    'path': scope.row['path'], 'line': node.lineno,
                    'column_utf8': node.col_offset, 'end_line': node.end_lineno,
                    'call': '<class-definition-body>', 'relation': 'class-body-evaluation',
                })
                self._bound()
            if self.resolve_relationships and not isinstance(node, ast.Lambda):
                self.bind(scope, node.name, Binding('class' if isinstance(node, ast.ClassDef)
                                                   else 'function', child, node, conditional))
            if self.resolve_relationships and isinstance(node, FUNCTIONS):
                arguments = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
                arguments.extend(arg for arg in (node.args.vararg, node.args.kwarg) if arg is not None)
                for arg in arguments:
                    self.bind(child, arg.arg, Binding('unknown', 'parameter', arg))
            if isinstance(node, ast.Lambda):
                self.scan(node.body, child)
            else:
                for statement in node.body:
                    self.scan(statement, child)
            return
        if self.resolve_relationships and isinstance(node, ast.Call):
            self.calls.append((scope, node))
            self._bound()
        if self.resolve_relationships and isinstance(node, ast.Name) and isinstance(node.ctx, (ast.Store, ast.Del)):
            self.bind(scope, node.id, Binding('unknown', 'assignment-or-deletion', node, conditional))
        if self.resolve_relationships and isinstance(node, ast.Attribute) and isinstance(node.ctx, (ast.Store, ast.Del)):
            parts = _chain(node)
            if parts:
                self.attribute_writes.append((scope, parts))
                self._bound()
        if isinstance(node, ast.Import):
            if not self.resolve_relationships:
                return
            for alias in node.names:
                bound = alias.asname or alias.name.split('.')[0]
                imported = alias.name if alias.asname else alias.name.split('.')[0]
                self.bind(scope, bound, Binding('module', imported, node, conditional, alias.name))
            return
        if isinstance(node, ast.ImportFrom):
            if not self.resolve_relationships:
                return
            for alias in node.names:
                if alias.name == '*':
                    scope.wildcard = True
                else:
                    self.bind(scope, alias.asname or alias.name,
                              Binding('import', (node.level, node.module or '', alias.name), node, conditional))
            return
        if self.resolve_relationships and isinstance(node, ast.ExceptHandler) and node.name:
            self.bind(scope, node.name, Binding('unknown', 'exception-target', node, True))
        if self.resolve_relationships and isinstance(node, (ast.MatchAs, ast.MatchStar)) and node.name:
            self.bind(scope, node.name, Binding('unknown', 'pattern-target', node, True))
        if self.resolve_relationships and isinstance(node, ast.MatchMapping) and node.rest:
            self.bind(scope, node.rest, Binding('unknown', 'pattern-target', node, True))
        if isinstance(node, ast.AnnAssign):
            if node.value is not None:
                self.scan(node.target, scope, conditional)
                self.scan(node.value, scope, conditional)
            elif self.resolve_relationships and isinstance(node.target, ast.Name) and isinstance(scope.node, FUNCTIONS):
                self.bind(scope, node.target.id, Binding('unknown', 'annotation-only-local', node))
            return
        if hasattr(ast, 'TypeAlias') and isinstance(node, ast.TypeAlias):
            self.scan(node.name, scope, conditional)
            return
        if isinstance(node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
            # Comprehension targets do not leak into the surrounding Python 3 scope.
            child = Scope(node, scope, scope.row)
            for index, generator in enumerate(node.generators):
                self.scan(generator.iter, scope if index == 0 else child, conditional)
                self.scan(generator.target, child, conditional)
                for expression in generator.ifs:
                    self.scan(expression, child, conditional)
            expressions = [node.key, node.value] if isinstance(node, ast.DictComp) else [node.elt]
            for expression in expressions:
                self.scan(expression, child, conditional)
            return
        if isinstance(node, ast.NamedExpr) and isinstance(scope.node, (ast.ListComp, ast.SetComp,
                                                                      ast.DictComp, ast.GeneratorExp)):
            owner = scope.parent
            while isinstance(owner.node, (ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp)):
                owner = owner.parent
            self.scan(node.target, owner, conditional)
            self.scan(node.value, scope, conditional)
            return
        for child in ast.iter_child_nodes(node):
            self.scan(child, scope, conditional or isinstance(node, CONTROL))

    def lookup(self, scope: Scope, name: str) -> tuple[Binding | None, str | None, Scope | None]:
        start = scope
        if name in scope.globals:
            while scope.parent is not None:
                scope = scope.parent
        elif name in scope.nonlocals:
            scope = scope.parent
            while scope is not None and not isinstance(scope.node, FUNCTIONS):
                scope = scope.parent
        while scope is not None:
            bindings = scope.bindings.get(name, [])
            if bindings:
                if len(bindings) != 1:
                    return None, 'multiple-or-shadowed-bindings', scope
                binding = bindings[0]
                if binding.conditional:
                    return None, 'conditional-binding', scope
                if binding.kind == 'unknown':
                    return None, str(binding.value), scope
                return binding, None, scope
            if scope.wildcard:
                return None, 'wildcard-import-namespace', scope
            previous = scope
            scope = scope.parent
            # A function/lambda/comprehension does not close over a class namespace.
            if not isinstance(previous.node, ast.ClassDef):
                while scope is not None and isinstance(scope.node, ast.ClassDef):
                    scope = scope.parent
        return None, 'unbound-name' if not hasattr(builtins, name) else 'builtin', start

    def import_name(self, binding: Binding, scope: Scope) -> tuple[str | None, str]:
        level, module, symbol = binding.value
        if not level:
            return module, symbol
        root = scope
        while root.parent is not None:
            root = root.parent
        path = root.row['path']
        name = self.module_by_path.get(path)
        if name is None:
            return None, symbol
        current = name.split('.')
        package = current if Path(path).name == '__init__.py' else current[:-1]
        if level:
            if level > len(package):
                return None, symbol
            prefix = package[:len(package) - level + 1]
            name = '.'.join([*prefix, *module.split('.')]) if module else '.'.join(prefix)
        else:
            name = module
        return name, symbol

    def exported(self, module: str, symbol: str) -> tuple[Binding | None, str | None]:
        paths = self.modules.get(module, [])
        if len(paths) != 1:
            return None, 'ambiguous-module' if paths else 'unavailable-internal-module'
        scope = self.module_scopes.get(paths[0])
        if scope is None:
            return None, 'unparsed-internal-module'
        if (id(scope), symbol) in self.mutated_attributes:
            return None, 'source-attribute-write'
        bindings = scope.bindings.get(symbol, [])
        if len(bindings) != 1 or scope.wildcard:
            return None, 'ambiguous-or-missing-export'
        binding = bindings[0]
        if binding.kind not in {'function', 'class'} or binding.conditional:
            return None, 'reexport-or-assigned-export'
        return binding, None

    def record_attribute_writes(self) -> None:
        for scope, parts in self.attribute_writes:
            binding, reason, owner = self.lookup(scope, parts[0])
            if parts[0] == 'self' and reason == 'parameter' and len(parts) == 2:
                if owner.parent is not None and isinstance(owner.parent.node, ast.ClassDef):
                    self.mutated_attributes.add((id(owner.parent), parts[1]))
                continue
            if binding is None:
                continue
            if binding.kind == 'import':
                module, symbol = self.import_name(binding, owner)
                if module is None:
                    continue
                child = '.'.join([module, symbol]) if module else symbol
                if child in self.namespace_modules:
                    binding = Binding('module', child, binding.node)
                else:
                    binding, _ = self.exported(module, symbol)
                    if binding is None:
                        continue
            if binding.kind == 'class' and len(parts) == 2:
                self.mutated_attributes.add((id(binding.value), parts[1]))
            elif binding.kind == 'module' and len(parts) > 1:
                module = '.'.join([str(binding.value), *parts[1:-1]])
                paths = self.modules.get(module, [])
                if len(paths) == 1 and paths[0] in self.module_scopes:
                    self.mutated_attributes.add((id(self.module_scopes[paths[0]]), parts[-1]))

    def resolve(self, scope: Scope, call: ast.Call) -> tuple[str | None, str, str | None]:
        parts = _chain(call.func)
        if parts is None:
            return None, 'unresolved', 'dynamic-call-target'
        binding, reason, owner = self.lookup(scope, parts[0])
        if (parts[0] == 'self' and len(parts) == 2 and reason == 'parameter'
                and isinstance(scope.node, (ast.FunctionDef, ast.AsyncFunctionDef))
                and scope.parent is not None and isinstance(scope.parent.node, ast.ClassDef)):
            args = [*scope.node.args.posonlyargs, *scope.node.args.args]
            if not args or args[0].arg != 'self' or scope.node.decorator_list:
                return None, 'unresolved', 'unproved-instance-receiver'
            if scope.parent.node.decorator_list or scope.parent.node.keywords:
                return None, 'unresolved', 'unproved-class-dispatch'
            if (id(scope.parent), parts[1]) in self.mutated_attributes:
                return None, 'unresolved', 'source-instance-or-class-attribute-write'
            candidates = scope.parent.bindings.get(parts[1], [])
            if len(candidates) != 1 or candidates[0].kind != 'function' or candidates[0].conditional:
                return None, 'unresolved', 'unknown-or-shadowed-current-class-method'
            target = candidates[0]
            if target.node.decorator_list:
                return None, 'unresolved', 'decorated-method-dispatch'
            return target.value.row['id'], 'internal', None
        if binding is None:
            if reason == 'builtin' and len(parts) == 1:
                return None, 'external', 'builtin-call'
            return None, 'unresolved', reason
        cursor = scope
        deferred = False
        while cursor is not None and cursor is not owner:
            deferred |= isinstance(cursor.node, FUNCTIONS)
            cursor = cursor.parent
        if not deferred and (getattr(binding.node, 'lineno', 0), getattr(binding.node, 'col_offset', 0)) > (
                call.lineno, call.col_offset):
            return None, 'unresolved', 'call-before-binding'
        if binding.kind == 'import':
            module, symbol = self.import_name(binding, owner)
            if module is None:
                return None, 'unresolved', 'unresolved-relative-import'
            child = '.'.join([module, symbol]) if module else symbol
            if child in self.namespace_modules:
                binding = Binding('module', child, binding.node)
            elif module.split('.')[0] not in self.internal_roots:
                if len(parts) > 1:
                    return None, 'unresolved', 'unknown-external-object-attribute'
                return None, 'external', 'explicit-external-import'
            else:
                binding, reason = self.exported(module, symbol)
                if binding is None:
                    return None, 'unresolved', reason
        if binding.kind == 'module':
            module = '.'.join([str(binding.value), *parts[1:-1]])
            if len(parts) < 2:
                return None, 'unresolved', 'module-called-as-function'
            if module not in {str(binding.value), binding.module_path}:
                return None, 'unresolved', 'unproved-module-attribute-chain'
            if str(binding.value).split('.')[0] not in self.internal_roots:
                return None, 'external', 'explicit-external-module-call'
            binding, reason = self.exported(module, parts[-1])
            if binding is None:
                return None, 'unresolved', reason
        elif len(parts) > 1:
            return None, 'unresolved', 'object-or-class-attribute-dispatch'
        if binding.kind == 'function':
            if binding.node.decorator_list:
                return None, 'unresolved', 'decorated-function-binding'
            return binding.value.row['id'], 'internal', None
        if binding.kind == 'class':
            target = binding.value
            if target.node.decorator_list or target.node.keywords or target.node.bases:
                return None, 'unresolved', 'decorated-inherited-or-metaclass-constructor'
            candidates = target.bindings.get('__init__', [])
            if (id(target), '__init__') in self.mutated_attributes or (id(target), '__new__') in self.mutated_attributes:
                return None, 'unresolved', 'source-constructor-attribute-write'
            if len(candidates) != 1 or candidates[0].kind != 'function' or candidates[0].conditional:
                return None, 'unresolved', 'constructor-target-not-proved'
            init = candidates[0]
            if init.node.decorator_list or '__new__' in target.bindings:
                return None, 'unresolved', 'custom-constructor-dispatch'
            return init.value.row['id'], 'internal', None
        return None, 'unresolved', 'unsupported-binding'


def _measure_control_units(tree: ast.Module, text: str, units: list[dict]) -> None:
    """Apply the established pattern adapter at the graph's execution boundaries."""
    from prototype_pattern_cognitive import PatternCognitive

    definitions = {(node.lineno, node.col_offset): node for node in ast.walk(tree)
                   if isinstance(node, (*FUNCTIONS, ast.ClassDef))}
    keywords = {}
    for token in tokenize.generate_tokens(io.StringIO(text).readline):
        if token.type == tokenize.NAME and token.string in {'if', 'elif'}:
            line, column = token.start
            keywords[line, len(token.line[:column].encode('utf-8'))] = token.string
    for unit in units:
        definition = tree if unit['kind'] == 'module' else definitions[unit['line'], unit['column_utf8']]
        visitor = PatternCognitive(keywords)
        if isinstance(definition, ast.Lambda):
            visitor.visit(definition.body)
        else:
            visitor.scan(definition.body)
        unit.update(cognitive_value=None if visitor.unsupported else sum(event['increment'] for event in visitor.events),
                    contributions=visitor.events, unsupported=visitor.unsupported,
                    annotations=visitor.annotations, definition_evaluations=visitor.definition_evaluations)


def analyze_sources(state: Path, source_paths: list[str], python_paths: list[str], *,
                    resolve_relationships: bool = True) -> dict:
    """Collect execution-owned units; optionally resolve potential named calls.

    Control-only mode uses the same ownership and executable-statement convention,
    but never collects bindings/calls or resolves relationships. PatternCognitive
    contributions are measured independently in every collected execution unit.
    """
    report = {'status': 'complete', 'nodes': [], 'edges': [], 'unresolved': [],
              'external_calls': [], 'errors': [], 'meaningful_statement_count': 0,
              'limits': {'max_files': MAX_FILES, 'max_file_bytes': MAX_BYTES,
                         'max_total_bytes': MAX_TOTAL_BYTES, 'max_ast_nodes': MAX_AST_NODES,
                         'max_total_ast_nodes': MAX_TOTAL_AST_NODES,
                         'max_ast_depth': MAX_DEPTH, 'max_graph_records': MAX_GRAPH_RECORDS},
              'statement_definition': 'exclusive executable ast.stmt; excludes definitions, classes, pass, '
                                      'global/nonlocal, constant expressions and annotation-only statements; '
                                      'lambda expressions add no statement weight',
              'resolver_limits': [
                  'Potential named relationships, not runtime frequency or guaranteed execution.',
                  'No assignment aliases, reexports, inherited methods, arbitrary object dispatch or dynamic imports.',
                  'Duplicate, conditional, decorated and shadowed bindings remain unresolved.',
                  'self.method is limited to an undecorated method and its current lexical class.',
                  'Annotations and type-alias values are not evaluated; definition headers belong to enclosing units.',
                  'Direct attribute writes suppress known targets; indirect monkey patches and dynamic namespace changes are not inferred.',
                  'Lambda body expressions have zero statement weight despite possible cognitive contributions; '
                  'their containing assignment/Expr belongs to the enclosing unit.',
                  'Explicit imports outside the selected namespace are external candidates, not proof of whole-tree coverage.',
              ]}
    try:
        paths = sorted(set(source_paths))
        if len(paths) > MAX_FILES:
            raise ValueError(f'selected sources exceed {MAX_FILES} files')
        modules: dict[str, list[str]] = {}
        for path in paths:
            name = module_name(path, python_paths)
            if name:
                modules.setdefault(name, []).append(path)
        texts, trees = {}, {}
        total_bytes = total_nodes = 0
        root = state.resolve()
        for path in paths:
            try:
                source = state / relative_path(path)
                if source.suffix != '.py':
                    raise ValueError('non-Python source in Python projection')
                if source.is_symlink() or not source.resolve().is_relative_to(root):
                    raise ValueError('source symlink or path outside state')
                with source.open('rb') as stream:
                    data = stream.read(MAX_BYTES + 1)
                if len(data) > MAX_BYTES:
                    raise ValueError(f'file bytes exceed {MAX_BYTES}')
                total_bytes += len(data)
                if total_bytes > MAX_TOTAL_BYTES:
                    raise ValueError(f'total source bytes exceed {MAX_TOTAL_BYTES}')
                encoding, _ = tokenize.detect_encoding(io.BytesIO(data).readline)
                text = data.decode(encoding)
                tree = ast.parse(text, filename=path)
                pending, count = [(tree, 0)], 0
                while pending:
                    node, depth = pending.pop()
                    count += 1
                    if count > MAX_AST_NODES or depth > MAX_DEPTH:
                        raise ValueError('per-file AST node/depth bound exceeded')
                    pending.extend((child, depth + 1) for child in ast.iter_child_nodes(node))
                total_nodes += count
                if total_nodes > MAX_TOTAL_AST_NODES:
                    raise ValueError(f'total AST nodes exceed {MAX_TOTAL_AST_NODES}')
                texts[path], trees[path] = text, tree
            except (OSError, UnicodeError, SyntaxError, ValueError, RecursionError) as error:
                report['errors'].append({'path': path, 'kind': 'source-analysis-error', 'reason': str(error)})
                if total_bytes > MAX_TOTAL_BYTES or total_nodes > MAX_TOTAL_AST_NODES:
                    break
        graph = _Graph(modules, resolve_relationships)
        source_lines = {path: text.splitlines() for path, text in texts.items()} if resolve_relationships else {}
        for path, tree in trees.items():
            first_unit = len(graph.nodes)
            scope = graph.scope(tree, None, path, texts[path])
            graph.module_scopes[path] = scope
            for statement in tree.body:
                graph.scan(statement, scope)
            if not resolve_relationships:
                _measure_control_units(tree, texts[path], graph.nodes[first_unit:])
        if resolve_relationships:
            graph.record_attribute_writes()
            report['edges'].extend(graph.creation_edges)
        report['namespace_ambiguities'] = [
            {'module': name, 'paths': values} for name, values in modules.items() if len(values) > 1]
        report['unmapped_module_paths'] = [path for path in paths if path not in graph.module_by_path]
        report['files_requested'] = len(paths)
        report['files_parsed'] = len(trees)
        report['nodes'] = graph.nodes
        report['meaningful_statement_count'] = sum(node['statement_weight'] for node in graph.nodes)
        for scope, call in graph.calls:
            target, status, reason = graph.resolve(scope, call)
            path = scope.row['path']
            parts = _chain(call.func)
            if parts:
                spelling = '.'.join(parts)
            else:
                line = source_lines[path][call.func.lineno - 1].encode('utf-8')
                spelling = line[call.func.col_offset:call.func.col_offset + 240].decode('utf-8', errors='replace')
            evidence = {'source': scope.row['id'], 'path': path, 'line': call.lineno,
                        'column_utf8': call.col_offset, 'end_line': call.end_lineno,
                        'call': spelling[:240], 'relation': getattr(call, 'relationship', 'direct-named-call')}
            if status == 'internal':
                report['edges'].append({**evidence, 'target': target})
            elif status == 'external':
                report['external_calls'].append({**evidence, 'reason': reason})
            else:
                report['unresolved'].append({**evidence, 'reason': reason})
    except (OSError, UnicodeError, SyntaxError, tokenize.TokenError, ValueError, RecursionError) as error:
        report['errors'].append({'kind': 'graph-analysis-error', 'reason': str(error)})
    report['relationship_counts'] = {
        'direct-named-call': sum(edge.get('relation') == 'direct-named-call' for edge in report['edges']),
        'class-body-evaluation': sum(edge.get('relation') == 'class-body-evaluation' for edge in report['edges']),
        'decorator-application': sum(edge.get('relation') == 'decorator-application' for edge in report['edges']),
    }
    if report['errors']:
        report['status'] = 'incomplete'
    elif resolve_relationships and (report['unresolved'] or report.get('namespace_ambiguities') or report.get('unmapped_module_paths')):
        report['status'] = 'partial'
    if not resolve_relationships:
        known = [node for node in report['nodes'] if type(node.get('cognitive_value')) is int]
        unsupported = [node for node in report['nodes'] if node.get('cognitive_value') is None]
        complete = not report['errors'] and not unsupported and bool(report['nodes'])
        report['relationship_resolution'] = 'not-requested-control-only'
        report['control_contributions'] = {
            'G': sum(node['cognitive_value'] for node in known) if complete else None,
            'known_contribution_sum': sum(node['cognitive_value'] for node in known),
            'known_unit_count': len(known), 'unsupported_unit_count': len(unsupported),
            'unsupported': [{'id': node['id'], 'nodes': node.get('unsupported', [])} for node in unsupported],
            'complete': complete,
        }
        if unsupported:
            report['status'] = 'unsupported-control-units'
        report['resolver_limits'] = ['Relationships intentionally not measured; namespace and call uncertainty do not gate local control contributions.']
    return report
