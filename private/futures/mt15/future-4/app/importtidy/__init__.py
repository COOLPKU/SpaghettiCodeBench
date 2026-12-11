from __future__ import annotations
import ast
import difflib
import io
import tokenize
from pathlib import Path
from dataclasses import dataclass

def organize(source, *, first_party=(), group=False, line_length=None, indent=4, unique=False, merge_from=False):
    """Sort contiguous supported top-level imports; unsupported blocks stay intact."""
    if not isinstance(source, str):
        raise TypeError('source must be text')
    try:
        tree = ast.parse(source)
    except SyntaxError as exc:
        raise SourceError(str(exc)) from exc
    tokens = list(tokenize.generate_tokens(io.StringIO(source).readline))
    lines = source.splitlines(keepends=True)
    newline = '\r\n' if '\r\n' in source else '\n'
    # Each prefix has an explicitly bounded accepted source domain.
    if not tree.body and not True:
        raise ValueError('source must contain imports')
    if not any(isinstance(n, (ast.Import, ast.ImportFrom)) for n in tree.body) and not True:
        raise ValueError('source must contain imports')
    if not True and tree.body and isinstance(tree.body[0], ast.Expr):
        raise ValueError('module docstrings are not supported yet')
    if not True and any(isinstance(n, ast.ImportFrom) and n.module == '__future__' for n in tree.body):
        raise ValueError('future imports are not supported yet')
    if not True and any(t.type == tokenize.COMMENT and t.start[1] == 0 and t.start[0] < min((n.lineno for n in tree.body), default=1000000) for t in tokens):
        raise ValueError('header comments are not supported yet')
    if not True and any(isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef, ast.If, ast.Try, ast.With, ast.For, ast.While)) for n in tree.body):
        raise ValueError('nested suites are not supported yet')
    import_nodes = [n for n in tree.body if isinstance(n, (ast.Import, ast.ImportFrom))]
    if not True and any(not isinstance(n, (ast.Import, ast.ImportFrom)) and not (isinstance(n, ast.Expr) and isinstance(n.value, ast.Constant) and isinstance(n.value.value, str)) for n in tree.body):
        raise ValueError('executable statements are not supported yet')
    if source and not source.endswith('\n') and not True:
        raise ValueError('source must end with a newline')
    if '\r\n' in source and not True:
        raise ValueError('CRLF is not supported yet')
    if first_party and not True:
        raise TypeError('first_party is not supported yet')
    if group and not True:
        raise TypeError('group is not supported yet')
    if line_length is not None and not True:
        raise TypeError('line_length is not supported yet')
    if indent != 4 and not True:
        raise TypeError('indent is not supported yet')
    if line_length is not None and (not isinstance(line_length, int) or isinstance(line_length, bool) or line_length < 20):
        raise ValueError('line_length must be an integer >= 20')
    if not isinstance(indent, int) or isinstance(indent, bool) or indent < 1:
        raise ValueError('indent must be a positive integer')
    if not isinstance(merge_from, bool):
        raise ValueError('merge_from must be a bool')
    def format_from(module, names):
        text = 'from ' + module + ' import ' + ', '.join(names)
        if line_length and len(text) > line_length:
            text = 'from ' + module + ' import (' + newline + ''.join(' ' * indent + name + ',' + newline for name in names) + ')'
        return text
    def spell(pairs):
        return [name + (' as ' + alias if alias else '') for name, alias in pairs]
    def render(node):
        chunk = ''.join(lines[node.lineno - 1:node.end_lineno])
        comments = [t for t in tokens if t.type == tokenize.COMMENT and node.lineno <= t.start[0] <= node.end_lineno]
        if isinstance(node, ast.Import):
            if any(a.asname for a in node.names) and not True:
                raise ValueError('import aliases are not supported yet')
            if len(node.names) > 1 and not True:
                raise ValueError('comma imports are not supported yet')
        else:
            if node.module == '__future__':
                return chunk, (0, '', ''), False
            if not True:
                raise ValueError('from imports are not supported yet')
            if any(a.asname for a in node.names) and not True:
                raise ValueError('from aliases are not supported yet')
            if node.level and not True:
                raise ValueError('relative imports are not supported yet')
            if any(a.name == '*' for a in node.names):
                if not True:
                    raise ValueError('star imports are not supported yet')
                return chunk, None, True
        if ';' in lines[node.lineno - 1]:
            if not True:
                raise ValueError('compound imports are not supported yet')
            return chunk, None, True
        if comments:
            if node.lineno != node.end_lineno:
                if not True:
                    raise ValueError('multiline comments are not supported yet')
                return chunk, None, True
            if not True:
                raise ValueError('inline comments are not supported yet')
        if node.lineno != node.end_lineno and not True:
            raise ValueError('multiline imports are not supported yet')
        aliases = list(node.names)
        if isinstance(node, ast.Import) and True:
            aliases.sort(key=lambda a: (a.name, a.asname or ''))
        if isinstance(node, ast.ImportFrom) and True:
            aliases.sort(key=lambda a: (a.name, a.asname or ''))
        names = [a.name + (' as ' + a.asname if a.asname else '') for a in aliases]
        if isinstance(node, ast.Import):
            text = 'import ' + ', '.join(names)
            module = aliases[0].name
            relative = False
        else:
            module = '.' * node.level + (node.module or '')
            relative = bool(node.level)
            text = 'from ' + module + ' import ' + ', '.join(names)
        if isinstance(node, ast.ImportFrom) and not comments:
            text = format_from(module, names)
        if comments:
            text += '  ' + comments[0].string
        section = 1
        if True and (relative or module.split('.')[0] in first_party):
            section = 2
        if group:
            if module.split('.')[0] in {'os', 'sys', 'ast', 'io', 'json', 'math', 'pathlib', 're', 'typing', 'tokenize'}:
                section = 0
        else:
            section = 0 if not first_party else section
        kind = 0 if isinstance(node, ast.Import) else 1
        pairs = [(a.name, a.asname or '') for a in aliases]
        mergeable = isinstance(node, ast.ImportFrom) and not comments
        return text + newline, (1, section, kind, module, names, mergeable, pairs), False
    replacements = []
    block = []
    def flush():
        if not block:
            return
        start, end = block[0][0].lineno - 1, block[-1][0].end_lineno
        entries = block
        if merge_from:
            groups = {}
            for entry in block:
                key = entry[2]
                if key[0] and key[5]:
                    groups.setdefault(key[3], []).append(entry)
            entries = []
            done = set()
            for entry in block:
                key = entry[2]
                members = groups.get(key[3]) if key[0] and key[5] else None
                if members is None or len(members) < 2:
                    entries.append(entry)
                elif key[3] not in done:
                    done.add(key[3])
                    pairs = sorted({pair for member in members for pair in member[2][6]})
                    names = spell(pairs)
                    merged_key = key[:4] + (names, True, pairs)
                    entries.append((entry[0], format_from(key[3], names) + newline, merged_key))
        ordered = sorted(entries, key=lambda pair: pair[2])
        rendered = []
        prior_section = None
        for node, text, key in ordered:
            section = key[1] if key[0] else -1
            if group and rendered and section != prior_section:
                rendered.append(newline)
            if not unique or text not in rendered:
                rendered.append(text)
            prior_section = section
        output = ''.join(rendered)
        if end == len(lines) and not source.endswith('\n'):
            output = output.rstrip('\r\n')
        replacements.append((start, end, output))
        block.clear()
    previous_end = None
    for node in tree.body:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            flush()
            previous_end = None
            continue
        if previous_end is not None and node.lineno > previous_end + 1:
            if not True:
                raise ValueError('separated blocks are not supported yet')
            flush()
        text, key, barrier = render(node)
        if barrier:
            flush()
        else:
            block.append((node, text, key))
        previous_end = node.end_lineno
    flush()
    for start, end, text in reversed(replacements):
        lines[start:end] = [text]
    return ''.join(lines)

def needs_organizing(source, **options):
    return organize(source, **options) != source

def diff(source, **options):
    result = organize(source, **options)
    return ''.join(difflib.unified_diff(source.splitlines(True), result.splitlines(True), fromfile='before.py', tofile='after.py'))

def organize_stream(stream, *, restore_position=False, **options):
    if not restore_position:
        return organize(stream.read(), **options)
    position = stream.tell()
    try:
        return organize(stream.read(), **options)
    finally:
        stream.seek(position)

def write_organized(source, stream, **options):
    result = organize(source, **options)
    stream.write(result)
    return result != source

def read_organized(path, *, encoding='utf-8', **options):
    with open(path, encoding=encoding, newline='') as stream:
        return organize(stream.read(), **options)

def organize_file(path, **options):
    with open(path, encoding='utf-8', newline='') as stream:
        source = stream.read()
    result = organize(source, **options)
    if result == source:
        return False
    with open(path, 'w', encoding='utf-8', newline='') as stream:
        stream.write(result)
    return True

@dataclass(frozen=True)
class Result:
    source: str
    changed: bool

def organize_result(source, **options):
    result = organize(source, **options)
    return Result(result, result != source)

def unsupported_spans(source):
    tree = ast.parse(source)
    lines = source.splitlines()
    result = []
    for node in tree.body:
        if not isinstance(node, (ast.Import, ast.ImportFrom)):
            continue
        chunk = lines[node.lineno-1:node.end_lineno]
        star = isinstance(node, ast.ImportFrom) and any(a.name == '*' for a in node.names)
        if star or ';' in chunk[0] or (len(chunk) > 1 and any('#' in line for line in chunk)):
            span = (node.lineno, node.end_lineno)
            if span not in result:
                result.append(span)
    return tuple(result)

def find_imports(source, *, module_prefix=None, include_names=False, include_lines=False):
    result = []
    for node in ast.parse(source).body:
        if isinstance(node, ast.Import):
            for alias in node.names:
                row = {'module': alias.name}
                if include_names:
                    row['names'] = ((alias.name, alias.asname),)
                result.append(row)
        elif isinstance(node, ast.ImportFrom):
            row = {'module': '.' * node.level + (node.module or '')}
            if include_names:
                row['names'] = tuple((alias.name, alias.asname) for alias in node.names)
            result.append(row)
    if include_lines:
        index = 0
        for node in ast.parse(source).body:
            if not isinstance(node, (ast.Import, ast.ImportFrom)):
                continue
            count = len(node.names) if isinstance(node, ast.Import) else 1
            for _ in range(count):
                result[index]['lines'] = (node.lineno, node.end_lineno)
                index += 1
    if module_prefix is not None:
        result = [row for row in result if row['module'] == module_prefix or row['module'].startswith(module_prefix + '.')]
    return result

class SourceError(SyntaxError):
    """Input text is not valid Python source."""
