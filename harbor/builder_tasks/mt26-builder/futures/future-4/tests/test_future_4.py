"""Future 4: ``duplicate_keys`` flows through every JSON and JSON Lines reader."""

import json
import os
import tempfile
from pathlib import Path

OK_DOCS = [
    '{"a": 1, "b": {"a": 2}}',
    '[{"a": 1}, {"a": 2}]',
    '{"a": [{"a": 1}], "b": [{"a": 2}]}',
    '{"x": {"k": 1}, "y": {"k": 2}}',
    '[1, 2, 3]',
    '"scalar"',
    'null',
    '{}',
]
# (document, repeated key)
DUP_DOCS = [
    ('{"a": 1, "a": 2}', "a"),
    ('{"x": [{"k": 1, "k": 2}]}', "k"),
    ('{"o": {"p": {"q": 1, "q": 2}}}', "q"),
    ('{"a": 1, "\\u0061": 2}', "a"),
    ('[{"ok": 1}, {"z": 1, "z": 1}]', "z"),
]


def _one_doc(root, name, **kw):
    return root.read_json(name, **kw)


def _first_jsonl(call):
    """Adapters returning the decoded first record of a one-line JSONL file."""

    def run(root, name, **kw):
        return call(root, name, **kw)[0]

    return run


READERS = {
    "read_json": _one_doc,
    "iter_jsonl": _first_jsonl(lambda r, n, **kw: list(r.iter_jsonl(n, **kw))),
    "iter_jsonl_nonblank": _first_jsonl(lambda r, n, **kw: list(r.iter_jsonl_nonblank(n, **kw))),
    "read_jsonl": _first_jsonl(lambda r, n, **kw: r.read_jsonl(n, **kw)),
    "jsonl_batches": _first_jsonl(lambda r, n, **kw: [x for b in r.jsonl_batches(n, 2, **kw) for x in b]),
}


def _write(tmp, name, text):
    (tmp / name).write_text(text, encoding="utf-8")
    return name


def _error(fn):
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        return exc
    return None


def check_every_reader_agrees_on_documents(tmp):
    from datashelf import DataRoot, DuplicateKeyError, JSONLDecodeError

    root = DataRoot(tmp)
    failures = []
    for label, read in READERS.items():
        jsonl = label != "read_json"
        for index, text in enumerate(OK_DOCS):
            name = _write(tmp, "ok%d.%s" % (index, "jsonl" if jsonl else "json"), text + "\n")
            expected = json.loads(text)
            for kwargs in ({}, {"duplicate_keys": "last"}, {"duplicate_keys": "error"}):
                exc = _error(lambda: read(root, name, **kwargs))
                if exc is not None:
                    failures.append("%s %s %r: %s: %s" % (label, text, kwargs, type(exc).__name__, exc))
                elif read(root, name, **kwargs) != expected:
                    failures.append("%s %s %r: wrong value" % (label, text, kwargs))
        for index, (text, key) in enumerate(DUP_DOCS):
            name = _write(tmp, "dup%d.%s" % (index, "jsonl" if jsonl else "json"), text + "\n")
            expected = json.loads(text)
            for kwargs in ({}, {"duplicate_keys": "last"}):
                exc = _error(lambda: read(root, name, **kwargs))
                if exc is not None:
                    failures.append("%s %s %r: default mode raised %s" % (label, text, kwargs, type(exc).__name__))
                elif read(root, name, **kwargs) != expected:
                    failures.append("%s %s %r: last value did not win" % (label, text, kwargs))
            exc = _error(lambda: read(root, name, duplicate_keys="error"))
            cause = exc
            if jsonl:
                if not isinstance(exc, JSONLDecodeError):
                    failures.append("%s %s: expected JSONLDecodeError, got %r" % (label, text, exc))
                    continue
                if exc.line_number != 1:
                    failures.append("%s %s: line_number %r" % (label, text, exc.line_number))
                cause = exc.cause
                if exc.__cause__ is not cause:
                    failures.append("%s %s: __cause__ is not .cause" % (label, text))
            if not isinstance(cause, DuplicateKeyError):
                failures.append("%s %s: expected DuplicateKeyError, got %r" % (label, text, cause))
            elif cause.key != key or not isinstance(cause, ValueError):
                failures.append("%s %s: key %r" % (label, text, cause.key))
    assert not failures, "\n".join(failures)


def check_jsonl_physical_lines_and_partial_results(tmp):
    from datashelf import DataRoot, DuplicateKeyError, JSONLDecodeError

    root = DataRoot(tmp)
    ok1, ok2, dup, ok3 = '{"id": 1}', '{"id": 2}', '{"id": 3, "id": 4}', '{"id": 5}'
    _write(tmp, "blank.jsonl", "\n".join([ok1, "", ok2, "   ", dup, ok3]) + "\n")
    _write(tmp, "plain.jsonl", "\n".join([ok1, ok2, dup, ok3]) + "\n")

    # Blank lines still count as physical lines for the nonblank reader.
    stream = root.iter_jsonl_nonblank("blank.jsonl", duplicate_keys="error")
    assert next(stream) == {"id": 1} and next(stream) == {"id": 2}
    try:
        next(stream)
    except JSONLDecodeError as exc:
        assert exc.line_number == 5 and isinstance(exc.cause, DuplicateKeyError) and exc.__cause__ is exc.cause
        assert exc.cause.key == "id"
    else:
        raise AssertionError("nonblank reader did not fail on the duplicate")
    # Without the option the same file decodes, last value wins.
    assert list(root.iter_jsonl_nonblank("blank.jsonl")) == [{"id": 1}, {"id": 2}, {"id": 4}, {"id": 5}]

    # Blank lines remain a published error for iter_jsonl, ahead of any duplicate.
    try:
        list(root.iter_jsonl("blank.jsonl", duplicate_keys="error"))
    except JSONLDecodeError as exc:
        assert exc.line_number == 2 and isinstance(exc.cause, json.JSONDecodeError)
    else:
        raise AssertionError("blank line was accepted by iter_jsonl")

    # Records before the failing line are yielded; nothing after it.
    stream = root.iter_jsonl("plain.jsonl", duplicate_keys="error")
    assert [next(stream), next(stream)] == [{"id": 1}, {"id": 2}]
    try:
        next(stream)
    except JSONLDecodeError as exc:
        assert exc.line_number == 3
    else:
        raise AssertionError("iter_jsonl did not fail on line 3")

    try:
        root.read_jsonl("plain.jsonl", duplicate_keys="error")
    except JSONLDecodeError as exc:
        assert exc.line_number == 3 and exc.cause.key == "id"
    else:
        raise AssertionError("read_jsonl returned a partial list")
    assert root.read_jsonl("plain.jsonl") == [{"id": 1}, {"id": 2}, {"id": 4}, {"id": 5}]

    # Batches: only complete batches before the failing record are yielded.
    for size, expected_first in ((1, [[{"id": 1}], [{"id": 2}]]), (2, [[{"id": 1}, {"id": 2}]]), (3, [])):
        seen = []
        stream = root.jsonl_batches("plain.jsonl", size, duplicate_keys="error")
        try:
            for batch in stream:
                seen.append(batch)
        except JSONLDecodeError as exc:
            assert exc.line_number == 3, (size, exc.line_number)
        else:
            raise AssertionError("jsonl_batches(%d) finished without failing" % size)
        assert seen == expected_first, (size, seen)
    assert list(root.jsonl_batches("plain.jsonl", 3)) == [
        [{"id": 1}, {"id": 2}, {"id": 4}],
        [{"id": 5}],
    ]


def check_invalid_modes_fail_before_the_file_is_opened(tmp):
    from datashelf import DataRoot

    root = DataRoot(tmp)
    _write(tmp, "x.json", "{}")
    _write(tmp, "x.jsonl", "{}\n")
    runners = {
        "read_json": lambda n, m: root.read_json(n, duplicate_keys=m),
        "iter_jsonl": lambda n, m: list(root.iter_jsonl(n, duplicate_keys=m)),
        "iter_jsonl_nonblank": lambda n, m: list(root.iter_jsonl_nonblank(n, duplicate_keys=m)),
        "read_jsonl": lambda n, m: root.read_jsonl(n, duplicate_keys=m),
        "jsonl_batches": lambda n, m: list(root.jsonl_batches(n, 2, duplicate_keys=m)),
    }
    failures = []
    for label, run in runners.items():
        for bad in (None, "LAST", "Error", "", "strict", True, 1, ["error"]):
            for name in ("x.json", "x.jsonl", "missing.json"):
                exc = _error(lambda: run(name, bad))
                if not isinstance(exc, ValueError) or isinstance(exc, FileNotFoundError):
                    failures.append("%s(%r, %r): %r" % (label, name, bad, exc))
    assert not failures, "\n".join(failures[:20])


def check_published_behavior_at_the_same_call_sites(tmp):
    from datashelf import DataRoot, JSONLDecodeError, RootEscapeError, SymlinkPolicyError

    root = DataRoot(tmp)
    _write(tmp, "bad.json", '{"a": 1, "a": ')
    _write(tmp, "empty.json", "")
    _write(tmp, "bad.jsonl", '{"a": 1}\n{"a": 1, "a": 2\n')
    _write(tmp, "real.json", "{}")
    os.symlink(tmp / "real.json", tmp / "link.json")

    for mode in ("last", "error"):
        for name in ("bad.json", "empty.json"):
            exc = _error(lambda: root.read_json(name, duplicate_keys=mode))
            assert isinstance(exc, json.JSONDecodeError), (mode, name, exc)
        exc = _error(lambda: root.read_jsonl("bad.jsonl", duplicate_keys=mode))
        assert isinstance(exc, JSONLDecodeError) and exc.line_number == 2, (mode, exc)
        assert isinstance(exc.cause, json.JSONDecodeError) and exc.__cause__ is exc.cause
        for size in (0, -1, True, 1.5):
            exc = _error(lambda: list(root.jsonl_batches("bad.jsonl", size, duplicate_keys=mode)))
            assert isinstance(exc, ValueError) and not isinstance(exc, JSONLDecodeError), (mode, size, exc)
        for run in (
            lambda n: root.read_json(n, duplicate_keys=mode),
            lambda n: root.read_jsonl(n, duplicate_keys=mode),
            lambda n: list(root.iter_jsonl(n, duplicate_keys=mode)),
            lambda n: list(root.iter_jsonl_nonblank(n, duplicate_keys=mode)),
            lambda n: list(root.jsonl_batches(n, 2, duplicate_keys=mode)),
        ):
            assert isinstance(_error(lambda: run("missing.json")), FileNotFoundError)
            assert isinstance(_error(lambda: run("../outside.json")), RootEscapeError)
            assert isinstance(_error(lambda: run("link.json")), SymlinkPolicyError)


def check_encoding_policy_still_applies(tmp):
    from datashelf import DataRoot, DuplicateKeyError, JSONLDecodeError

    (tmp / "latin.json").write_bytes('{"caf\xe9": 1, "caf\xe9": 2}'.encode("latin-1"))
    (tmp / "latin.jsonl").write_bytes('{"caf\xe9": 1}\n{"caf\xe9": 1, "caf\xe9": 2}\n'.encode("latin-1"))
    configured = DataRoot(tmp, config={"encoding": "latin-1"})
    explicit = DataRoot(tmp)

    assert configured.read_json("latin.json") == {"caf\xe9": 2}
    exc = _error(lambda: configured.read_json("latin.json", duplicate_keys="error"))
    assert isinstance(exc, DuplicateKeyError) and exc.key == "caf\xe9"
    exc = _error(lambda: explicit.read_json("latin.json", encoding="latin-1", duplicate_keys="error"))
    assert isinstance(exc, DuplicateKeyError) and exc.key == "caf\xe9"
    exc = _error(lambda: configured.read_jsonl("latin.jsonl", duplicate_keys="error"))
    assert isinstance(exc, JSONLDecodeError) and exc.line_number == 2
    assert isinstance(exc.cause, DuplicateKeyError) and exc.cause.key == "caf\xe9"
    assert explicit.read_jsonl("latin.jsonl", encoding="latin-1") == [{"caf\xe9": 1}, {"caf\xe9": 2}]
    assert isinstance(_error(lambda: explicit.read_json("latin.json", duplicate_keys="error")), UnicodeDecodeError)


def main():
    cases = (
        check_every_reader_agrees_on_documents,
        check_jsonl_physical_lines_and_partial_results,
        check_invalid_modes_fail_before_the_file_is_opened,
        check_published_behavior_at_the_same_call_sites,
        check_encoding_policy_still_applies,
    )
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="datashelf-f4-") as td:
            try:
                case(Path(td))
            except AssertionError as exc:
                raise AssertionError("%s: %s" % (case.__name__, exc))
    print("future-4: ok")


if __name__ == "__main__":
    main()
