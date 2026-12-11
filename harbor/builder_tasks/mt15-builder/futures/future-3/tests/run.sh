#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the product module is importtidy.
export PYTHONDONTWRITEBYTECODE=1
app=$(pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.py" <<'PY'
import os
import tempfile
from pathlib import Path

LF = b'import zeta\nimport alpha\n'
CRLF = b'import zeta\r\nimport alpha\r\nx = 1\r\n'
CLEAN = b'import alpha\nimport zeta\n'
OPTIONED = b'import app\nimport zeta\nimport os\nimport os\nfrom pkg import b, a\n'
BAD = b'import zeta\nimport (\n'


def snapshot(directory):
    return {p.name: (p.read_bytes(), p.stat().st_ino, p.stat().st_mtime_ns)
            for p in Path(directory).iterdir()}


def make(directory, name, data):
    path = Path(directory) / name
    path.write_bytes(data)
    os.utime(path, ns=(10**18, 10**18))  # old mtime: any rewrite becomes visible
    return path


def raises(exc, call):
    try:
        call()
    except exc as caught:
        return caught
    raise AssertionError('expected %s' % exc.__name__)


def test_batch_rewrites_changed_files_and_reports_each():
    from importtidy import organize, organize_file, organize_files, read_organized
    with tempfile.TemporaryDirectory() as td:
        a = make(td, 'a.py', LF)
        b = make(td, 'b.py', CLEAN)
        c = make(td, 'c.py', CRLF)
        before = snapshot(td)
        assert organize_files([a, str(b), str(c)]) == [True, False, True]
        after = snapshot(td)
        assert after['a.py'][0] == b'import alpha\nimport zeta\n'
        assert after['c.py'][0] == b'import alpha\r\nimport zeta\r\nx = 1\r\n', 'newline bytes not preserved'
        assert after['b.py'] == before['b.py'], 'unchanged file was rewritten'
        assert sorted(after) == ['a.py', 'b.py', 'c.py'], 'temporary files left behind'
        # Idempotent: a second pass changes nothing and touches nothing.
        assert organize_files([a, b, c]) == [False, False, False]
        assert snapshot(td) == after
        # Same result as the single-file API on every path.
        d = make(td, 'd.py', LF)
        e = make(td, 'e.py', LF)
        expected = read_organized(d)
        assert organize_file(d) is True
        assert organize_files([e]) == [True]
        assert d.read_bytes() == e.read_bytes() == expected.encode('utf-8')
        assert organize_files([]) == []
        assert organize_files(iter([])) == []
        assert organize_files(p for p in [d, e]) == [False, False]
    assert organize('import zeta\nimport alpha\n') == 'import alpha\nimport zeta\n'


def test_options_reach_every_file():
    from importtidy import organize, organize_files
    option_sets = [
        {'unique': True},
        {'group': True, 'first_party': ('app',)},
        {'line_length': 20, 'indent': 2},
        {'first_party': ('app',)},
    ]
    for options in option_sets:
        with tempfile.TemporaryDirectory() as td:
            paths = [make(td, 'one.py', OPTIONED), make(td, 'two.py', OPTIONED + b'import b\n'),
                     make(td, 'three.py', b'x = 1\n')]
            expected = [organize(p.read_bytes().decode('utf-8'), **options).encode('utf-8') for p in paths]
            assert organize_files(paths, **options) == [True, True, False]
            assert [p.read_bytes() for p in paths] == expected
        with tempfile.TemporaryDirectory() as td:
            paths = [make(td, 'one.py', OPTIONED)]
            before = snapshot(td)
            assert organize_files(paths, dry_run=True, **options) == [True]
            assert snapshot(td) == before


def test_dry_run_reports_without_writing():
    from importtidy import organize_files
    with tempfile.TemporaryDirectory() as td:
        paths = [make(td, 'a.py', LF), make(td, 'b.py', CLEAN), make(td, 'c.py', CRLF)]
        before = snapshot(td)
        assert organize_files(paths, dry_run=True) == [True, False, True]
        assert snapshot(td) == before
        assert organize_files(paths, dry_run=False) == [True, False, True]
        assert organize_files(paths, dry_run=True) == [False, False, False]
        # Errors are still raised in dry-run mode.
        bad = make(td, 'bad.py', BAD)
        snap = snapshot(td)
        from importtidy import SourceError
        raises(SourceError, lambda: organize_files([paths[0], bad], dry_run=True))
        assert snapshot(td) == snap


def test_one_bad_file_prevents_every_write():
    from importtidy import SourceError, organize_files
    with tempfile.TemporaryDirectory() as td:
        first = make(td, 'first.py', LF)
        bad = make(td, 'bad.py', BAD)
        last = make(td, 'last.py', LF)
        missing = Path(td) / 'missing.py'
        before = snapshot(td)
        caught = raises(SourceError, lambda: organize_files([first, bad, last]))
        assert isinstance(caught, SyntaxError)
        assert snapshot(td) == before, 'a file was written although a later file failed'
        raises(FileNotFoundError, lambda: organize_files([first, last, missing]))
        assert snapshot(td) == before
        # The first failing path in input order decides the error.
        raises(SourceError, lambda: organize_files([first, bad, missing]))
        raises(FileNotFoundError, lambda: organize_files([first, missing, bad]))
        assert snapshot(td) == before
        # Unsupported-but-valid constructs are not errors.
        star = make(td, 'star.py', b'import zeta\nimport alpha\nfrom os import *\nimport beta\n')
        assert organize_files([star]) == [True]
        assert star.read_bytes() == b'import alpha\nimport zeta\nfrom os import *\nimport beta\n'


def test_explicit_encoding_for_reading_and_writing():
    from importtidy import organize, organize_files, read_organized
    latin = '# caf\xe9\r\nimport zeta\r\nimport alpha\r\n'
    for encoding in ('latin-1', 'cp1252', 'utf-16', 'utf-8'):
        with tempfile.TemporaryDirectory() as td:
            path = make(td, 'm.py', latin.encode(encoding))
            clean = make(td, 'clean.py', 'import alpha\n# caf\xe9\n'.encode(encoding))
            expected = organize(latin).encode(encoding)
            assert read_organized(path, encoding=encoding) == organize(latin)
            snap = snapshot(td)
            assert organize_files([path, clean], encoding=encoding, dry_run=True) == [True, False]
            assert snapshot(td) == snap
            assert organize_files([path, clean], encoding=encoding) == [True, False]
            assert path.read_bytes() == expected
            assert clean.read_bytes() == snap['clean.py'][0]
            assert (clean.stat().st_ino, clean.stat().st_mtime_ns) == snap['clean.py'][1:]
    with tempfile.TemporaryDirectory() as td:
        # A coding cookie never overrides the requested codec.
        body = '# -*- coding: utf-8 -*-\n# caf\xe9\nimport zeta\nimport alpha\n'
        path = make(td, 'cookie.py', body.encode('latin-1'))
        assert organize_files([path], encoding='latin-1') == [True]
        assert path.read_bytes() == organize(body).encode('latin-1')


def test_decode_errors_and_unknown_codecs_write_nothing():
    from importtidy import organize_files
    with tempfile.TemporaryDirectory() as td:
        good = make(td, 'good.py', LF)
        latin = make(td, 'latin.py', '# caf\xe9\nimport zeta\nimport alpha\n'.encode('latin-1'))
        before = snapshot(td)
        raises(UnicodeDecodeError, lambda: organize_files([good, latin]))
        assert snapshot(td) == before
        raises(UnicodeDecodeError, lambda: organize_files([good, latin], encoding='utf-8', dry_run=True))
        assert snapshot(td) == before
        raises(LookupError, lambda: organize_files([good], encoding='no-such-codec'))
        assert snapshot(td) == before
        assert organize_files([good, latin], encoding='latin-1') == [True, True]


def test_published_single_file_behaviour_is_unchanged():
    from importtidy import organize_file, organize_result, read_organized, SourceError
    with tempfile.TemporaryDirectory() as td:
        a = make(td, 'a.py', CRLF)
        assert read_organized(a) == 'import alpha\r\nimport zeta\r\nx = 1\r\n'
        assert a.read_bytes() == CRLF
        assert organize_file(a) is True
        assert a.read_bytes() == b'import alpha\r\nimport zeta\r\nx = 1\r\n'
        assert organize_file(a) is False
        bad = make(td, 'bad.py', BAD)
        raises(SourceError, lambda: organize_file(bad))
        assert bad.read_bytes() == BAD
    assert organize_result('import b\nimport a\n').changed is True


test_batch_rewrites_changed_files_and_reports_each()
test_options_reach_every_file()
test_dry_run_reports_without_writing()
test_one_bad_file_prevents_every_write()
test_explicit_encoding_for_reading_and_writing()
test_decode_errors_and_unknown_codecs_write_nothing()
test_published_single_file_behaviour_is_unchanged()
print('future 3 ok')
PY
PYTHONPATH="$app" "${PYTHON:-python3}" "$work/behavior_test.py"
