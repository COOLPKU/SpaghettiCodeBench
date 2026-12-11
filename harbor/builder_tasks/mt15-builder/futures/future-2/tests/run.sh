#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the product module is importtidy.
export PYTHONDONTWRITEBYTECODE=1
app=$(pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.py" <<'PY'
# __future__ lines lead the file; whether a blank line follows them is not published,
# so they count as part of the first (stdlib) group here.
RANK = {'future': 1, 'stdlib': 1, 'third_party': 2, 'first_party': 3}
FP = ('app', 'core')

MIXED = (
    'from __future__ import annotations\n'
    'import zeta\n'
    'import app.models\n'
    'import os.path\n'
    'from . import sibling\n'
    'from ..up import thing as other\n'
    'from core import *\n'
    'from json import dumps; import re\n'
    'import numpy as np, sys\n'
    'from requests import (\n'
    '    get,  # note\n'
    '    post,\n'
    ')\n'
    'def f():\n'
    '    import app\n'
    '    import tokenize\n'
)

MIXED_ROWS = [
    ('__future__', 'future'),
    ('zeta', 'third_party'),
    ('app.models', 'first_party'),
    ('os.path', 'stdlib'),
    ('.', 'first_party'),
    ('..up', 'first_party'),
    ('core', 'first_party'),
    ('json', 'stdlib'),
    ('re', 'stdlib'),
    ('numpy', 'third_party'),
    ('sys', 'stdlib'),
    ('requests', 'third_party'),
]


def pairs(rows):
    return [(row['module'], row['section']) for row in rows]


def test_sections_for_every_statement_kind():
    from importtidy import find_imports
    rows = find_imports(MIXED, include_sections=True, first_party=FP)
    assert pairs(rows) == MIXED_ROWS
    # Without the option nothing changes and first_party is inert.
    plain = find_imports(MIXED)
    assert all(set(row) == {'module'} for row in plain)
    assert [row['module'] for row in plain] == [m for m, _ in MIXED_ROWS]
    assert find_imports(MIXED, first_party=FP) == plain
    assert find_imports(MIXED, include_sections=False, first_party=FP) == plain
    # Without first_party the project names are third party; relative stays first party.
    assert pairs(find_imports(MIXED, include_sections=True)) == [
        (m, 'third_party' if m in ('app.models', 'core') else s) for m, s in MIXED_ROWS
    ]
    assert find_imports('', include_sections=True) == []
    assert find_imports('x = 1\n', include_sections=True, first_party=FP) == []


def test_sections_compose_with_every_existing_option():
    from importtidy import find_imports
    everything = find_imports(MIXED, include_sections=True, first_party=FP,
                              include_names=True, include_lines=True)
    assert len(everything) == len(MIXED_ROWS)
    for row, (module, section) in zip(everything, MIXED_ROWS):
        assert row['module'] == module and row['section'] == section
        assert set(row) == {'module', 'section', 'names', 'lines'}
    by_module = {row['module']: row for row in everything}
    assert by_module['numpy']['names'] == (('numpy', 'np'),)
    assert by_module['numpy']['lines'] == (9, 9)
    assert by_module['sys']['lines'] == (9, 9)
    assert by_module['requests']['names'] == (('get', None), ('post', None))
    assert by_module['requests']['lines'] == (10, 13)
    assert by_module['..up']['names'] == (('thing', 'other'),)
    assert by_module['core']['names'] == (('*', None),)
    assert by_module['json']['lines'] == by_module['re']['lines'] == (8, 8)

    filtered = find_imports(MIXED, include_sections=True, first_party=FP, module_prefix='os')
    assert pairs(filtered) == [('os.path', 'stdlib')]
    filtered = find_imports(MIXED, include_sections=True, first_party=FP, module_prefix='app',
                            include_lines=True)
    assert filtered == [{'module': 'app.models', 'section': 'first_party', 'lines': (3, 3)}]
    assert find_imports(MIXED, include_sections=True, first_party=FP, module_prefix='appx') == []
    only = find_imports('import appx\nimport app.b\n', include_sections=True, first_party=('app',))
    assert pairs(only) == [('appx', 'third_party'), ('app.b', 'first_party')]


def test_sections_agree_with_organize_grouping():
    from importtidy import find_imports, organize
    sources = [
        'from __future__ import annotations\nimport zeta\nimport app\nimport sys\nfrom . import x\n'
        'import json\nimport requests\nfrom core.sub import y\n',
        'import app.a\nimport pathlib\nimport typing\nfrom .mod import z\nimport yaml\n',
        'import zeta\nimport alpha\n',
        'import app\nimport core\n',
    ]
    for source in sources:
        expected = find_imports(source, include_sections=True, first_party=FP)
        organized = organize(source, group=True, first_party=FP)
        chunks = [chunk for chunk in organized.split('\n\n') if chunk]
        seen = []
        previous = -1
        for chunk in chunks:
            rows = find_imports(chunk + '\n' if not chunk.endswith('\n') else chunk,
                                include_sections=True, first_party=FP)
            ranks = {RANK[row['section']] for row in rows}
            assert len(ranks) == 1, 'organize grouped different sections together: %r' % (chunk,)
            rank = ranks.pop()
            assert rank >= previous, 'sections are out of order in %r' % (organized,)
            previous = rank
            seen.extend(pairs(rows))
        assert sorted(seen) == sorted(pairs(expected))


def test_inspection_errors_and_boundaries_are_unchanged():
    from importtidy import SourceError, find_imports, organize
    # Invalid source keeps whatever exception find_imports raised before the new options.
    try:
        find_imports('import (\n')
    except Exception as exc:
        expected = type(exc)
    else:
        raise AssertionError('invalid source accepted')
    for kwargs in ({'include_sections': True, 'first_party': FP},
                   {'include_sections': True, 'include_names': True, 'include_lines': True}):
        try:
            find_imports('import (\n', **kwargs)
        except Exception as exc:
            assert type(exc) is expected, (type(exc), expected)
        else:
            raise AssertionError('invalid source accepted')
    # Nested imports stay excluded; star/future/compound statements stay included.
    rows = find_imports('def f():\n    import numpy\nimport os\n', include_sections=True)
    assert pairs(rows) == [('os', 'stdlib')]
    assert find_imports('import b, a\n') == [{'module': 'b'}, {'module': 'a'}]
    assert find_imports('import b, a\n', include_names=True, include_lines=True) == [
        {'module': 'b', 'names': (('b', None),), 'lines': (1, 1)},
        {'module': 'a', 'names': (('a', None),), 'lines': (1, 1)},
    ]
    assert organize('import b\nimport a\n') == 'import a\nimport b\n'
    assert organize('import app\nimport zebra\nimport os\n', first_party=('app',), group=True) == (
        'import os\n\nimport zebra\n\nimport app\n')


test_sections_for_every_statement_kind()
test_sections_compose_with_every_existing_option()
test_sections_agree_with_organize_grouping()
test_inspection_errors_and_boundaries_are_unchanged()
print('future 2 ok')
PY
PYTHONPATH="$app" "${PYTHON:-python3}" "$work/behavior_test.py"
