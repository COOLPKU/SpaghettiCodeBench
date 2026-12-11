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

# (name, options, source, organize(source, **options) with ignore_case=False,
#  organize(source, ignore_case=True, **options))
CASES = [
    ('plain module order',
     {},
     'import zeta\nimport Alpha\nimport beta\nimport Gamma\n',
     'import Alpha\nimport Gamma\nimport beta\nimport zeta\n',
     'import Alpha\nimport beta\nimport Gamma\nimport zeta\n'),
    ('equal ignoring case: exact order breaks the tie',
     {},
     'import b\nimport B\nimport a\n',
     'import B\nimport a\nimport b\n',
     'import a\nimport B\nimport b\n'),
    ('comma import aliases',
     {},
     'import Zeta as z, alpha, Beta\n',
     'import Beta, Zeta as z, alpha\n',
     'import alpha, Beta, Zeta as z\n'),
    ('from-import module order',
     {},
     'from Zeta import q\nfrom alpha import r\nfrom Beta import s\n',
     'from Beta import s\nfrom Zeta import q\nfrom alpha import r\n',
     'from alpha import r\nfrom Beta import s\nfrom Zeta import q\n'),
    ('from-import name order',
     {},
     'from pkg import Zeta, alpha, Beta as b, beta\n',
     'from pkg import Beta as b, Zeta, alpha, beta\n',
     'from pkg import alpha, Beta as b, beta, Zeta\n'),
    ('alias tie within one name',
     {},
     'from pkg import x as B, x as a\n',
     'from pkg import x as B, x as a\n',
     'from pkg import x as a, x as B\n'),
    ('relative modules',
     {},
     'from .Zed import a\nfrom .alpha import b\n',
     'from .Zed import a\nfrom .alpha import b\n',
     'from .alpha import b\nfrom .Zed import a\n'),
    ('plain imports still precede from-imports',
     {},
     'from Alpha import a\nimport Zeta\nfrom beta import b\nimport alpha\n',
     'import Zeta\nimport alpha\nfrom Alpha import a\nfrom beta import b\n',
     'import alpha\nimport Zeta\nfrom Alpha import a\nfrom beta import b\n'),
    ('sections classify by exact spelling',
     {'group': True, 'first_party': ('App',)},
     'import Zeta\nimport App\nimport yaml\nimport os\nimport OS\nimport app\n',
     'import os\n\nimport OS\nimport Zeta\nimport app\nimport yaml\n\nimport App\n',
     'import os\n\nimport app\nimport OS\nimport yaml\nimport Zeta\n\nimport App\n'),
    ('first_party without grouping',
     {'first_party': ('Mine',)},
     'import Mine\nimport zeta\nimport Alpha\nimport beta\n',
     'import Alpha\nimport beta\nimport zeta\nimport Mine\n',
     'import Alpha\nimport beta\nimport zeta\nimport Mine\n'),
    ('barriers and code still split blocks',
     {},
     'import B\nimport a\nfrom os import *\nimport D\nimport c\nx = 1\nimport F\nimport e\n',
     'import B\nimport a\nfrom os import *\nimport D\nimport c\nx = 1\nimport F\nimport e\n',
     'import a\nimport B\nfrom os import *\nimport c\nimport D\nx = 1\nimport e\nimport F\n'),
    ('unique only drops identical statements',
     {'unique': True},
     'import a\nimport A\nimport a\n',
     'import A\nimport a\n',
     'import A\nimport a\n'),
    ('wrapping keeps the folded order',
     {'line_length': 30, 'indent': 2},
     'from Package import Zed, alpha, Beta_long_name\n',
     'from Package import (\n  Beta_long_name,\n  Zed,\n  alpha,\n)\n',
     'from Package import (\n  alpha,\n  Beta_long_name,\n  Zed,\n)\n'),
    ('trailing comments travel with their import',
     {},
     'import b  # lower\nimport B  # upper\nimport a  # first\n',
     'import B  # upper\nimport a  # first\nimport b  # lower\n',
     'import a  # first\nimport B  # upper\nimport b  # lower\n'),
    ('future imports stay first',
     {},
     'from __future__ import annotations\nimport b\nimport A\n',
     'from __future__ import annotations\nimport A\nimport b\n',
     'from __future__ import annotations\nimport A\nimport b\n'),
    ('crlf',
     {},
     'import b\r\nimport A\r\nimport a\r\n',
     'import A\r\nimport a\r\nimport b\r\n',
     'import A\r\nimport a\r\nimport b\r\n'),
    ('no final newline',
     {},
     'import c\nimport B\nimport a',
     'import B\nimport a\nimport c',
     'import a\nimport B\nimport c'),
]


def raises(exc, call):
    try:
        call()
    except exc as caught:
        return caught
    raise AssertionError('expected %s' % exc.__name__)


def test_table_through_organize():
    from importtidy import organize
    for name, options, source, plain, folded in CASES:
        assert organize(source, **options) == plain, name
        assert organize(source, ignore_case=False, **options) == plain, name
        got = organize(source, ignore_case=True, **options)
        assert got == folded, '%s: %r != %r' % (name, got, folded)
        compile(got, '<folded>', 'exec')
        assert organize(got, ignore_case=True, **options) == got, '%s: not idempotent' % name


def test_every_entry_point_follows_the_policy():
    from importtidy import (diff, needs_organizing, organize, organize_file, organize_result,
                            organize_stream, read_organized, write_organized)
    # 'a' before 'B' is sorted for ignore_case but not for the default order.
    mixed = 'import a\nimport B\n'
    default = 'import B\nimport a\n'
    assert organize(mixed) == default
    assert needs_organizing(mixed) is True
    assert needs_organizing(mixed, ignore_case=True) is False
    assert needs_organizing(default) is False
    assert needs_organizing(default, ignore_case=True) is True
    assert diff(mixed, ignore_case=True) == ''
    assert diff(default) == ''
    text = diff(default, ignore_case=True)
    assert text.startswith('--- before.py') and '+++ after.py' in text
    assert '+import a' in text.replace('\r', '')
    result = organize_result(default, ignore_case=True)
    assert (result.source, result.changed) == (mixed, True)
    result = organize_result(mixed, ignore_case=True)
    assert (result.source, result.changed) == (mixed, False)
    stream = io.StringIO(default)
    assert organize_stream(stream, ignore_case=True) == mixed
    assert not stream.closed
    stream = io.StringIO('# head\n' + default)
    stream.seek(len('# head\n'))
    assert organize_stream(stream, ignore_case=True, restore_position=True, unique=True) == mixed
    assert stream.tell() == len('# head\n')
    sink = io.StringIO()
    assert write_organized(default, sink, ignore_case=True) is True
    assert sink.getvalue() == mixed
    sink = io.StringIO()
    assert write_organized(mixed, sink, ignore_case=True) is False
    assert sink.getvalue() == mixed
    with tempfile.TemporaryDirectory() as td:
        path = Path(td) / 'mod.py'
        path.write_bytes(default.encode('utf-8'))
        assert read_organized(path, ignore_case=True) == mixed
        assert read_organized(str(path), encoding='utf-8', ignore_case=True) == mixed
        assert read_organized(path) == default
        assert organize_file(path) is False
        assert path.read_bytes() == default.encode('utf-8')
        assert organize_file(path, ignore_case=True) is True
        assert path.read_bytes() == mixed.encode('utf-8')
        assert organize_file(path, ignore_case=True) is False
        crlf = Path(td) / 'crlf.py'
        crlf.write_bytes(b'import b\r\nimport A\r\nimport a\r\n')
        assert organize_file(crlf, ignore_case=True, group=True) is True
        assert crlf.read_bytes() == b'import A\r\nimport a\r\nimport b\r\n'


def test_errors_and_validation():
    from importtidy import SourceError, needs_organizing, organize, organize_file, organize_stream
    for bad in ('import b\nimport (\n', 'from pkg import Z, a\nimport (\n'):
        for flag in (False, True):
            caught = raises(SourceError, lambda: organize(bad, ignore_case=flag))
            assert isinstance(caught, SyntaxError)
            raises(SourceError, lambda: needs_organizing(bad, ignore_case=flag))
    for junk in (1, 0, None, 'yes', ()):
        raises(ValueError, lambda: organize('import b\nimport a\n', ignore_case=junk))
        raises(ValueError, lambda: needs_organizing('x = 1\n', ignore_case=junk))
    raises(ValueError, lambda: organize('import a\n', line_length=5, ignore_case=True))
    with tempfile.TemporaryDirectory() as td:
        bad = Path(td) / 'bad.py'
        bad.write_bytes(b'import b\nimport (\n')
        raises(SourceError, lambda: organize_file(bad, ignore_case=True))
        assert bad.read_bytes() == b'import b\nimport (\n'
        good = Path(td) / 'good.py'
        good.write_bytes(b'import b\nimport A\n')
        raises(ValueError, lambda: organize_file(good, ignore_case='yes'))
        assert good.read_bytes() == b'import b\nimport A\n'
    stream = io.StringIO('import b\nimport (\n')
    raises(SourceError, lambda: organize_stream(stream, ignore_case=True))
    assert not stream.closed


def test_published_earlier_behaviour_still_holds():
    from importtidy import find_imports, organize, unsupported_spans
    assert organize('import zeta\nimport alpha\n') == 'import alpha\nimport zeta\n'
    assert organize('from pkg import b, a\n') == 'from pkg import a, b\n'
    assert organize('import app\nimport zebra\nimport os\n', first_party=('app',), group=True) == (
        'import os\n\nimport zebra\n\nimport app\n')
    assert unsupported_spans('from os import *\nimport a; import b\n') == ((1, 1), (2, 2))
    assert find_imports('import B\nimport a\n') == [{'module': 'B'}, {'module': 'a'}]


test_table_through_organize()
test_every_entry_point_follows_the_policy()
test_errors_and_validation()
test_published_earlier_behaviour_still_holds()
print('future 5 ok')
PY
PYTHONPATH="$app" "${PYTHON:-python3}" "$work/behavior_test.py"
