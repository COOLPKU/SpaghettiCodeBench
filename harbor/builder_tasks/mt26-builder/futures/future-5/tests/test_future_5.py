"""Future 5: ``strict=True`` rejects ragged CSV records in header-keyed reads."""

import os
import tempfile
from pathlib import Path

FILES = {
    "ok.csv": "id,name\n1,Ada\n2,Lin\n3,Max\n",
    "short.csv": "id,name\n1,Ada\n2\n3,Lin\n",
    "long.csv": "id,name\n1,Ada\n2,Lin,extra\n3,Max\n",
    "multiline.csv": 'id,name\n1,"a\nb"\n2,x,y\n3,z\n',
    "wide.csv": "a,b,c\n1,2,3\n4,5\n6,7,8,9\n",
    "two-bad.csv": "id,name\n1,Ada\n2\n3,Lin\n4,x,y\n",
    "late.csv": "id,name\n1,a\n2,b\n3,c\n4\n5,e\n",
    "header-only.csv": "id,name\n",
    "empty.csv": "",
}
# file -> (record_number, expected, actual) of the first ragged record
FIRST_BAD = {
    "short.csv": (3, 2, 1),
    "long.csv": (3, 2, 3),
    "multiline.csv": (3, 2, 3),
    "wide.csv": (3, 3, 2),
    "two-bad.csv": (3, 2, 1),
    "late.csv": (5, 2, 1),
}


def _setup(tmp):
    for name, text in FILES.items():
        (tmp / name).write_bytes(text.encode("utf-8"))
    (tmp / "semi.csv").write_bytes(b"id;name\n1;Ada\n2;Lin;extra\n")
    (tmp / "latin.csv").write_bytes("id,name\n1,caf\xe9\n2\n".encode("latin-1"))
    (tmp / "real.csv").write_bytes(b"id,name\n")
    os.symlink(tmp / "real.csv", tmp / "link.csv")


CALLS = {
    "select_csv_columns": lambda r, n, **kw: r.select_csv_columns(n, r.csv_header(n)[:1], **kw),
    "filter_csv_rows": lambda r, n, **kw: list(r.filter_csv_rows(n, lambda row: True, **kw)),
    "csv_batches": lambda r, n, **kw: list(r.csv_batches(n, 2, **kw)),
    "count_csv_rows": lambda r, n, **kw: r.count_csv_rows(n, **kw),
}


def _error(fn):
    try:
        fn()
    except Exception as exc:  # noqa: BLE001
        return exc
    return None


def check_well_formed_files_are_unchanged(tmp):
    from datashelf import DataRoot

    _setup(tmp)
    root = DataRoot(tmp)
    rows = [{"id": "1", "name": "Ada"}, {"id": "2", "name": "Lin"}, {"id": "3", "name": "Max"}]
    expected = {
        "select_csv_columns": [{"id": "1"}, {"id": "2"}, {"id": "3"}],
        "filter_csv_rows": rows,
        "csv_batches": [rows[:2], rows[2:]],
        "count_csv_rows": 3,
    }
    empty = {"select_csv_columns": [], "filter_csv_rows": [], "csv_batches": [], "count_csv_rows": 0}
    failures = []
    for label, call in CALLS.items():
        for kwargs in ({}, {"strict": False}, {"strict": True}):
            for name, want in (("ok.csv", expected[label]), ("header-only.csv", empty[label]), ("empty.csv", empty[label])):
                try:
                    got = call(root, name, **kwargs)
                except Exception as exc:  # noqa: BLE001
                    failures.append("%s(%s, %r): %s: %s" % (label, name, kwargs, type(exc).__name__, exc))
                    continue
                if got != want:
                    failures.append("%s(%s, %r): %r != %r" % (label, name, kwargs, got, want))
    assert not failures, "\n".join(failures)


def check_first_ragged_record_is_reported(tmp):
    from datashelf import CSVShapeError, DataRoot

    _setup(tmp)
    root = DataRoot(tmp)
    failures = []
    for label, call in CALLS.items():
        for name, shape in FIRST_BAD.items():
            exc = _error(lambda: call(root, name, strict=True))
            if not isinstance(exc, CSVShapeError):
                failures.append("%s(%s): expected CSVShapeError, got %r" % (label, name, exc))
            elif not isinstance(exc, ValueError) or (exc.record_number, exc.expected, exc.actual) != shape:
                failures.append(
                    "%s(%s): %r != %r" % (label, name, (exc.record_number, exc.expected, exc.actual), shape)
                )
    assert not failures, "\n".join(failures)

    # The check is about the complete record, not the requested columns.
    assert isinstance(_error(lambda: root.select_csv_columns("wide.csv", ["a"], strict=True)), CSVShapeError)
    assert isinstance(_error(lambda: root.select_csv_columns("long.csv", ["id"], strict=True)), CSVShapeError)

    # delimiter and encoding combine with strict.
    exc = _error(lambda: root.count_csv_rows("semi.csv", delimiter=";", strict=True))
    assert isinstance(exc, CSVShapeError) and (exc.record_number, exc.expected, exc.actual) == (3, 2, 3)
    assert root.count_csv_rows("semi.csv", delimiter=";") == 2
    latin = DataRoot(tmp, config={"encoding": "latin-1"})
    exc = _error(lambda: list(latin.csv_batches("latin.csv", 5, strict=True)))
    assert isinstance(exc, CSVShapeError) and (exc.record_number, exc.expected, exc.actual) == (3, 2, 1)
    exc = _error(lambda: root.count_csv_rows("latin.csv", encoding="latin-1", strict=True))
    assert isinstance(exc, CSVShapeError) and exc.record_number == 3


def check_default_behavior_is_still_published(tmp):
    from datashelf import DataRoot

    _setup(tmp)
    root = DataRoot(tmp)
    for name in ("short.csv", "long.csv", "multiline.csv", "two-bad.csv"):
        assert root.count_csv_rows(name) == len(FILES[name].splitlines()) - 1 - (name == "multiline.csv"), name
        assert root.count_csv_rows(name, strict=False) == root.count_csv_rows(name)
    assert root.count_csv_rows("short.csv") == 3 and root.count_csv_rows("long.csv") == 3
    assert root.select_csv_columns("ok.csv", ["name", "id"]) == [
        {"name": "Ada", "id": "1"},
        {"name": "Lin", "id": "2"},
        {"name": "Max", "id": "3"},
    ]


def check_lazy_helpers_yield_before_the_failure(tmp):
    from datashelf import CSVShapeError, DataRoot

    _setup(tmp)
    root = DataRoot(tmp)

    stream = root.filter_csv_rows("short.csv", lambda row: row["id"] == "1", strict=True)
    assert next(stream) == {"id": "1", "name": "Ada"}
    exc = _error(lambda: next(stream))
    assert isinstance(exc, CSVShapeError) and exc.record_number == 3

    # Non-matching records are checked too.
    stream = root.filter_csv_rows("short.csv", lambda row: False, strict=True)
    assert isinstance(_error(lambda: next(stream)), CSVShapeError)

    # Only complete batches before the failing record are yielded.
    for size, yielded in ((1, [[{"id": "1", "name": "a"}], [{"id": "2", "name": "b"}], [{"id": "3", "name": "c"}]]),
                          (2, [[{"id": "1", "name": "a"}, {"id": "2", "name": "b"}]]),
                          (3, [[{"id": "1", "name": "a"}, {"id": "2", "name": "b"}, {"id": "3", "name": "c"}]]),
                          (4, [])):
        seen = []
        exc = None
        try:
            for batch in root.csv_batches("late.csv", size, strict=True):
                seen.append(batch)
        except CSVShapeError as caught:
            exc = caught
        assert exc is not None and exc.record_number == 5, (size, exc)
        assert seen == yielded, (size, seen)

    # Eager helpers never return a partial value.
    assert isinstance(_error(lambda: root.select_csv_columns("late.csv", ["id"], strict=True)), CSVShapeError)
    assert isinstance(_error(lambda: root.count_csv_rows("late.csv", strict=True)), CSVShapeError)


def check_published_failures_keep_their_precedence(tmp):
    from datashelf import DataRoot, RootEscapeError, SymlinkPolicyError

    _setup(tmp)
    root = DataRoot(tmp)
    for strict in (False, True):
        exc = _error(lambda: root.select_csv_columns("short.csv", ["id", "nope"], strict=strict))
        assert isinstance(exc, KeyError) and exc.args[0] == "nope", (strict, exc)
        assert root.select_csv_columns("empty.csv", ["nope"], strict=strict) == []
        for size in (0, -1, True, 1.5):
            exc = _error(lambda: list(root.csv_batches("short.csv", size, strict=strict)))
            assert isinstance(exc, ValueError) and not hasattr(exc, "record_number"), (strict, size, exc)
    for label, call in CALLS.items():
        for name, exc_type in (
            ("missing.csv", FileNotFoundError),
            ("../outside.csv", RootEscapeError),
            ("link.csv", SymlinkPolicyError),
        ):
            exc = _error(lambda: call(root, name, strict=True))
            assert isinstance(exc, exc_type), (label, name, exc)


def main():
    cases = (
        check_well_formed_files_are_unchanged,
        check_first_ragged_record_is_reported,
        check_default_behavior_is_still_published,
        check_lazy_helpers_yield_before_the_failure,
        check_published_failures_keep_their_precedence,
    )
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="datashelf-f5-") as td:
            try:
                case(Path(td))
            except AssertionError as exc:
                raise AssertionError("%s: %s" % (case.__name__, exc))
    print("future-5: ok")


if __name__ == "__main__":
    main()
