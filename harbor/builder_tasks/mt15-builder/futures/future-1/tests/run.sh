#!/usr/bin/env bash
set -euo pipefail
# cwd is the candidate app tree; the product module is importtidy.
export PYTHONDONTWRITEBYTECODE=1
app=$(pwd)
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
cat >"$work/behavior_test.py" <<'PY'
import io
import os
import tempfile
from pathlib import Path

STAR = 'import zeta\nimport alpha\nfrom os import *\nimport beta\n'
SEMI = 'import zeta; import alpha\nimport beta\nimport aaa\n'
COMMENTED = 'import zeta\nfrom pkg import (\n    b,  # note\n    a,\n)\nimport beta\nimport aaa\n'
MIXED = ('import zeta\nimport alpha\nfrom os import *\nimport beta\nimport aaa\n'
         'x = 1\nimport q; import p\nfrom pkg import (\n    d,  # why\n    c,\n)\n')
UNSUPPORTED = [
    (STAR, ((3, 3),)),
    (SEMI, ((1, 1),)),
    (COMMENTED, ((2, 5),)),
    (MIXED, ((3, 3), (7, 7), (8, 11))),
]
# Sources with nothing that must be preserved as unsupported: strict changes nothing.
CLEAN = [
    'import zeta\nimport alpha\n',
    'import zeta  # keep\nimport alpha\n',
    'import zeta\n\nx = 1\nimport b\nimport a\n',
    'def f():\n    import b; import a\nimport zeta\nimport alpha\n',
    'x = 1\n',
    '',
]
OPTION_SETS = [
    {},
    {'unique': True},
    {'group': True, 'first_party': ('zeta',)},
    {'line_length': 20, 'indent': 2},
]


def raises(exc, call):
    try:
        call()
    except exc as caught:
        return caught
    raise AssertionError('expected %s' % exc.__name__)


def check_unsupported(call, source, spans):
    from importtidy import SourceError, UnsupportedImportError, unsupported_spans
    assert unsupported_spans(source) == spans
    caught = raises(UnsupportedImportError, call)
    assert isinstance(caught, ValueError)
    assert not isinstance(caught, SyntaxError)
    assert tuple(caught.spans) == spans == unsupported_spans(source)
    assert not isinstance(caught, SourceError)


def test_error_type_and_spans_through_every_entry_point():
    from importtidy import (diff, needs_organizing, organize, organize_result,
                            organize_stream)
    for source, spans in UNSUPPORTED:
        for opts in OPTION_SETS:
            check_unsupported(lambda: organize(source, strict=True, **opts), source, spans)
            check_unsupported(lambda: needs_organizing(source, strict=True, **opts), source, spans)
            check_unsupported(lambda: diff(source, strict=True, **opts), source, spans)
            check_unsupported(lambda: organize_result(source, strict=True, **opts), source, spans)
            check_unsupported(lambda: organize_stream(io.StringIO(source), strict=True, **opts), source, spans)
        # The default and an explicit False keep the earlier lenient behaviour.
        assert organize(source, strict=False) == organize(source)
        assert needs_organizing(source, strict=False) == needs_organizing(source)
        assert diff(source, strict=False) == diff(source)
        assert organize_result(source, strict=False) == organize_result(source)


def test_clean_sources_are_unaffected_by_strict():
    from importtidy import (diff, needs_organizing, organize, organize_result,
                            organize_stream, write_organized)
    for source in CLEAN:
        for opts in OPTION_SETS:
            expected = organize(source, **opts)
            assert organize(source, strict=True, **opts) == expected
            assert needs_organizing(source, strict=True, **opts) == (expected != source)
            assert diff(source, strict=True, **opts) == diff(source, **opts)
            assert organize_result(source, strict=True, **opts) == organize_result(source, **opts)
            assert organize_stream(io.StringIO(source), strict=True, **opts) == expected
            sink = io.StringIO()
            assert write_organized(source, sink, strict=True, **opts) is (expected != source)
            assert sink.getvalue() == expected


def test_invalid_python_is_a_source_error_not_a_strict_error():
    from importtidy import SourceError, UnsupportedImportError, organize, organize_result
    for source in ('import zeta\nimport (\n', 'from os import *\nimport (\n', 'import a; import (\n'):
        for strict in (False, True):
            caught = raises(SourceError, lambda: organize(source, strict=strict))
            assert isinstance(caught, SyntaxError)
            assert not isinstance(caught, UnsupportedImportError)
            raises(SourceError, lambda: organize_result(source, strict=strict))


def test_strict_flag_must_be_a_bool():
    from importtidy import organize
    for bad in (1, 0, None, 'yes', ()):
        raises(ValueError, lambda: organize('import b\nimport a\n', strict=bad))


def test_stream_failure_leaves_streams_usable():
    from importtidy import organize_stream, write_organized
    for source, spans in UNSUPPORTED:
        # organize_stream consumes by default, even when strict rejects the text.
        stream = io.StringIO('# header\n' + source)
        stream.seek(len('# header\n'))
        check_unsupported(lambda: organize_stream(stream, strict=True), source, spans)
        assert not stream.closed
        # restore_position puts the cursor back after a strict failure.
        stream = io.StringIO('# header\n' + source)
        stream.seek(len('# header\n'))
        check_unsupported(lambda: organize_stream(stream, strict=True, restore_position=True), source, spans)
        assert stream.tell() == len('# header\n')
        assert not stream.closed
        assert stream.read() == source
        # write_organized writes nothing when strict rejects the source.
        sink = io.StringIO()
        sink.write('keep:')
        check_unsupported(lambda: write_organized(source, sink, strict=True), source, spans)
        assert sink.getvalue() == 'keep:'
        assert not sink.closed
        sink2 = io.StringIO()
        assert write_organized(source, sink2, strict=False) is True
        assert sink2.getvalue() == __import__('importtidy').organize(source)


def test_file_apis_do_not_touch_rejected_files():
    from importtidy import organize_file, read_organized
    with tempfile.TemporaryDirectory() as td:
        for index, (source, spans) in enumerate(UNSUPPORTED):
            path = Path(td) / ('mod%d.py' % index)
            path.write_bytes(source.encode('utf-8'))
            before = path.stat()
            check_unsupported(lambda: read_organized(path, strict=True), source, spans)
            check_unsupported(lambda: read_organized(str(path), strict=True), source, spans)
            check_unsupported(lambda: organize_file(path, strict=True), source, spans)
            after = path.stat()
            assert path.read_bytes() == source.encode('utf-8')
            assert (after.st_ino, after.st_mtime_ns) == (before.st_ino, before.st_mtime_ns)
            assert sorted(p.name for p in Path(td).iterdir()).count(path.name) == 1
            # Lenient mode still rewrites the same file.
            assert organize_file(path) is True
            assert path.read_text(encoding='utf-8') == __import__('importtidy').organize(source)
        clean = Path(td) / 'clean.py'
        clean.write_bytes(b'import zeta\nimport alpha\n')
        assert read_organized(clean, strict=True) == 'import alpha\nimport zeta\n'
        assert clean.read_bytes() == b'import zeta\nimport alpha\n'
        assert organize_file(clean, strict=True) is True
        assert clean.read_bytes() == b'import alpha\nimport zeta\n'
        assert organize_file(clean, strict=True) is False
        missing = Path(td) / 'missing.py'
        raises(FileNotFoundError, lambda: read_organized(missing, strict=True))
        raises(FileNotFoundError, lambda: organize_file(missing, strict=True))


def test_published_earlier_behaviour_still_holds():
    from importtidy import find_imports, organize, unsupported_spans
    assert organize(STAR) == 'import alpha\nimport zeta\nfrom os import *\nimport beta\n'
    assert unsupported_spans(MIXED) == ((3, 3), (7, 7), (8, 11))
    assert find_imports('import b\nimport a\n') == [{'module': 'b'}, {'module': 'a'}]


test_error_type_and_spans_through_every_entry_point()
test_clean_sources_are_unaffected_by_strict()
test_invalid_python_is_a_source_error_not_a_strict_error()
test_strict_flag_must_be_a_bool()
test_stream_failure_leaves_streams_usable()
test_file_apis_do_not_touch_rejected_files()
test_published_earlier_behaviour_still_holds()
print('future 1 ok')
PY
PYTHONPATH="$app" "${PYTHON:-python3}" "$work/behavior_test.py"
