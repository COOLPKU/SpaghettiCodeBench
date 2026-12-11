#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the product module is importtidy.
export PYTHONDONTWRITEBYTECODE=1
app=$(pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.py" <<'PY'
import io
import tempfile
from pathlib import Path

# (name, options, source, expected organize(source, merge_from=True, **options))
CASES = [
    ('basic names are unioned and ordered',
     {},
     'from pkg import b\nimport zeta\nfrom pkg import a, c\nfrom other import x\nfrom pkg import b as bb\n',
     'import zeta\nfrom other import x\nfrom pkg import a, b, b as bb, c\n'),
    ('identical name/alias pairs appear once',
     {},
     'from pkg import x as y\nfrom pkg import x as y, z\nfrom pkg import z\n',
     'from pkg import x as y, z\n'),
    ('relative modules merge on exact spelling',
     {},
     'from . import b\nfrom . import a, b\n',
     'from . import a, b\n'),
    ('dotted relative modules',
     {},
     'from .pkg import q\nfrom .pkg import p\n',
     'from .pkg import p, q\n'),
    ('parenthesized and continued statements merge',
     {},
     'from pkg import (\n    b,\n    a,\n)\nfrom pkg import c\nfrom pkg import \\\n    d\n',
     'from pkg import a, b, c, d\n'),
    ('star imports and compound lines are barriers',
     {},
     'from pkg import b\nfrom pkg import a\nfrom os import *\nfrom pkg import d\nfrom pkg import c\n'
     'from pkg import f; import q\nfrom pkg import e\n',
     'from pkg import a, b\nfrom os import *\nfrom pkg import c, d\nfrom pkg import f; import q\nfrom pkg import e\n'),
    ('blank lines, comments and code separate blocks',
     {},
     'from pkg import b\n\nfrom pkg import a\n# note\nfrom pkg import d\nfrom pkg import c\nx = 1\nfrom pkg import f\nfrom pkg import e\n',
     'from pkg import b\n\nfrom pkg import a\n# note\nfrom pkg import c, d\nx = 1\nfrom pkg import e, f\n'),
    ('future imports are never merged',
     {},
     'from __future__ import annotations\nfrom __future__ import division\nfrom pkg import b\nfrom pkg import a\n',
     'from __future__ import annotations\nfrom __future__ import division\nfrom pkg import a, b\n'),
    ('plain imports and single statements are untouched',
     {},
     'import b, c\nimport a\nimport a\nfrom pkg import x, w\nfrom solo import y\n',
     'import a\nimport a\nimport b, c\nfrom pkg import w, x\nfrom solo import y\n'),
    ('docstring and header survive',
     {},
     '#!/usr/bin/env python\n"""doc"""\nfrom pkg import b\nfrom pkg import a\n',
     '#!/usr/bin/env python\n"""doc"""\nfrom pkg import a, b\n'),
    ('wrapping applies to the merged statement',
     {'line_length': 40},
     'from package.module import alpha_name\nfrom package.module import beta_name, gamma_name\nfrom p import a\nfrom p import b\n',
     'from p import a, b\nfrom package.module import (\n    alpha_name,\n    beta_name,\n    gamma_name,\n)\n'),
    ('wrapping indent is honoured',
     {'line_length': 30, 'indent': 2},
     'from package.module import alpha_name\nfrom package.module import beta_name\n',
     'from package.module import (\n  alpha_name,\n  beta_name,\n)\n'),
    ('sections and first-party grouping',
     {'group': True, 'first_party': ('app',)},
     'from app import b\nimport os\nfrom zeta import q\nfrom app import a\nfrom os import path\nfrom zeta import p\n',
     'import os\nfrom os import path\n\nfrom zeta import p, q\n\nfrom app import a, b\n'),
    ('unique still collapses identical plain statements',
     {'unique': True},
     'import a\nimport a\nfrom pkg import b\nfrom pkg import b\nfrom pkg import c\n',
     'import a\nfrom pkg import b, c\n'),
    ('no final newline',
     {},
     'from pkg import b\nfrom pkg import a',
     'from pkg import a, b'),
    ('crlf',
     {},
     'from pkg import b\r\nfrom pkg import a\r\nimport z\r\n',
     'import z\r\nfrom pkg import a, b\r\n'),
]


def raises(exc, call):
    try:
        call()
    except exc as caught:
        return caught
    raise AssertionError('expected %s' % exc.__name__)


def test_merge_table_through_organize():
    from importtidy import organize
    for name, options, source, expected in CASES:
        got = organize(source, merge_from=True, **options)
        assert got == expected, '%s: %r != %r' % (name, got, expected)
        compile(got, '<merged>', 'exec')
        assert organize(got, merge_from=True, **options) == got, '%s: not idempotent' % name
        # Off by default and when False: the published sorting only.
        assert organize(source, **options) == organize(source, merge_from=False, **options)


def test_commented_statements_stay_separate():
    from importtidy import organize
    source = 'from pkg import b  # keep\nfrom pkg import c\nfrom pkg import a\nfrom pkg import e  # why\n'
    got = organize(source, merge_from=True)
    assert sorted(got.splitlines()) == sorted([
        'from pkg import a, c', 'from pkg import b  # keep', 'from pkg import e  # why'])
    assert got.endswith('\n')
    compile(got, '<merged>', 'exec')
    assert organize(got, merge_from=True) == got
    # A commented multiline statement is a barrier and is preserved verbatim.
    verbatim = 'from pkg import (\n    b,  # note\n    a,\n)\n'
    got = organize('from pkg import z\n' + verbatim + 'from pkg import y\nfrom pkg import x\n', merge_from=True)
    assert got == 'from pkg import z\n' + verbatim + 'from pkg import x, y\n'


def test_every_entry_point_applies_the_policy():
    from importtidy import (diff, needs_organizing, organize, organize_file, organize_result,
                            organize_stream, read_organized, write_organized)
    already_sorted = 'from pkg import a\nfrom pkg import b\n'
    merged = 'from pkg import a, b\n'
    assert organize(already_sorted) == already_sorted
    assert organize(already_sorted, merge_from=True) == merged
    assert needs_organizing(already_sorted) is False
    assert needs_organizing(already_sorted, merge_from=True) is True
    assert needs_organizing(merged, merge_from=True) is False
    assert diff(already_sorted) == ''
    text = diff(already_sorted, merge_from=True)
    assert text.startswith('--- before.py') and '+++ after.py' in text and '+from pkg import a, b' in text
    assert diff(merged, merge_from=True) == ''
    result = organize_result(already_sorted, merge_from=True)
    assert (result.source, result.changed) == (merged, True)
    result = organize_result(already_sorted)
    assert (result.source, result.changed) == (already_sorted, False)
    stream = io.StringIO(already_sorted)
    assert organize_stream(stream, merge_from=True) == merged
    assert not stream.closed
    stream = io.StringIO('# head\n' + already_sorted)
    stream.seek(len('# head\n'))
    assert organize_stream(stream, merge_from=True, restore_position=True) == merged
    assert stream.tell() == len('# head\n')
    sink = io.StringIO()
    assert write_organized(already_sorted, sink, merge_from=True) is True
    assert sink.getvalue() == merged
    sink = io.StringIO()
    assert write_organized(merged, sink, merge_from=True) is False
    assert sink.getvalue() == merged
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / 'mod.py'
        path.write_bytes(already_sorted.encode('utf-8'))
        assert read_organized(path, merge_from=True) == merged
        assert read_organized(str(path), encoding='utf-8', merge_from=True) == merged
        assert read_organized(path) == already_sorted
        assert path.read_bytes() == already_sorted.encode('utf-8')
        assert organize_file(path) is False
        assert organize_file(path, merge_from=True) is True
        assert path.read_bytes() == merged.encode('utf-8')
        assert organize_file(path, merge_from=True) is False
        crlf = Path(td) / 'crlf.py'
        crlf.write_bytes(b'from pkg import b\r\nfrom pkg import a\r\n')
        assert organize_file(crlf, merge_from=True, unique=True) is True
        assert crlf.read_bytes() == b'from pkg import a, b\r\n'


def test_errors_and_validation():
    from importtidy import SourceError, needs_organizing, organize, organize_stream, organize_file
    for bad in ('from pkg import b\nfrom pkg import (\n', 'from pkg import b\nimport (\n'):
        for merge in (False, True):
            caught = raises(SourceError, lambda: organize(bad, merge_from=merge))
            assert isinstance(caught, SyntaxError)
            raises(SourceError, lambda: needs_organizing(bad, merge_from=merge))
    for junk in (1, 0, None, 'yes', ()):
        raises(ValueError, lambda: organize('from pkg import b\nfrom pkg import a\n', merge_from=junk))
        raises(ValueError, lambda: needs_organizing('x = 1\n', merge_from=junk))
    # Earlier option validation is unchanged.
    raises(ValueError, lambda: organize('import a\n', line_length=5, merge_from=True))
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / 'bad.py'
        path.write_bytes(b'from pkg import b\nfrom pkg import (\n')
        before = path.read_bytes()
        raises(SourceError, lambda: organize_file(path, merge_from=True))
        assert path.read_bytes() == before
        good = Path(td) / 'good.py'
        good.write_bytes(b'from pkg import b\nfrom pkg import a\n')
        raises(ValueError, lambda: organize_file(good, merge_from='yes'))
        assert good.read_bytes() == b'from pkg import b\nfrom pkg import a\n'
    stream = io.StringIO('from pkg import b\nfrom pkg import (\n')
    raises(SourceError, lambda: organize_stream(stream, merge_from=True))
    assert not stream.closed


def test_published_earlier_behaviour_still_holds():
    from importtidy import find_imports, organize, unsupported_spans
    assert organize('import zeta\nimport alpha\n') == 'import alpha\nimport zeta\n'
    assert organize('from pkg import b, a\n') == 'from pkg import a, b\n'
    assert organize('import app\nimport zebra\nimport os\n', first_party=('app',), group=True) == (
        'import os\n\nimport zebra\n\nimport app\n')
    assert organize('from pkg import (\n    b,\n    a,\n)\n') == 'from pkg import a, b\n'
    assert unsupported_spans('from os import *\nimport a; import b\n') == ((1, 1), (2, 2))
    assert find_imports('from pkg import a\nfrom pkg import b\n') == [{'module': 'pkg'}, {'module': 'pkg'}]


test_merge_table_through_organize()
test_commented_statements_stay_separate()
test_every_entry_point_applies_the_policy()
test_errors_and_validation()
test_published_earlier_behaviour_still_holds()
print('future 4 ok')
PY
PYTHONPATH="$app" "${PYTHON:-python3}" "$work/behavior_test.py"
