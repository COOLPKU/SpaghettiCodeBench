"""Future 1: config ``max_file_size`` is enforced by every content API."""

import os
import tempfile
from pathlib import Path

LIMIT = 64

# kind -> (content within the cap, content above the cap)
CONTENT = {
    "raw": (b"abc\ndef\n", b"abcdefgh\n" * 20),
    "csv": (b"id,name\n1,Ada\n", b"id,name\n" + b"1,Ada\n" * 30),
    "tsv": (b"a\tb\n1\t2\n", b"a\tb\n" + b"1\t2\n" * 50),
    "json": (b'{"a": [1, 2]}', b'{"a": "' + b"x" * 100 + b'"}'),
    "jsonl": (b'{"a": 1}\n{"a": 2}\n', b'{"a": 1}\n' * 20),
}


def _drain_open(stream):
    with stream:
        return stream.read()


def _manifest_entry(root, name):
    return [{"path": name, "size": 1, "sha256": "0" * 64}]


# (label, kind, call(root, name)); lazy iterators are consumed with list().
ENTRY_POINTS = [
    ("open_bytes", "raw", lambda r, n: _drain_open(r.open_bytes(n))),
    ("read_bytes", "raw", lambda r, n: r.read_bytes(n)),
    ("open_text", "raw", lambda r, n: _drain_open(r.open_text(n))),
    ("read_text", "raw", lambda r, n: r.read_text(n)),
    ("digest", "raw", lambda r, n: r.digest(n)),
    ("iter_lines", "raw", lambda r, n: list(r.iter_lines(n))),
    ("read_lines", "raw", lambda r, n: r.read_lines(n)),
    ("line_count", "raw", lambda r, n: r.line_count(n)),
    ("iter_byte_lines", "raw", lambda r, n: list(r.iter_byte_lines(n))),
    ("iter_chunks", "raw", lambda r, n: list(r.iter_chunks(n, 4))),
    ("read_chunks", "raw", lambda r, n: r.read_chunks(n, 4)),
    ("read_range", "raw", lambda r, n: r.read_range(n, 0, 1)),
    ("read_prefix", "raw", lambda r, n: r.read_prefix(n, 1)),
    ("read_many", "raw", lambda r, n: r.read_many([n])),
    ("read_many_bytes", "raw", lambda r, n: r.read_many_bytes([n])),
    ("read_many_text", "raw", lambda r, n: r.read_many_text([n])),
    ("file_summary", "raw", lambda r, n: r.file_summary(n)),
    ("file_summaries", "raw", lambda r, n: r.file_summaries([n])),
    ("build_manifest", "raw", lambda r, n: r.build_manifest([n])),
    ("verify_manifest", "raw", lambda r, n: r.verify_manifest(_manifest_entry(r, n))),
    ("iter_csv", "csv", lambda r, n: list(r.iter_csv(n))),
    ("read_csv", "csv", lambda r, n: r.read_csv(n)),
    ("csv_header", "csv", lambda r, n: r.csv_header(n)),
    ("select_csv_columns", "csv", lambda r, n: r.select_csv_columns(n, ["id"])),
    ("filter_csv_rows", "csv", lambda r, n: list(r.filter_csv_rows(n, lambda row: True))),
    ("csv_batches", "csv", lambda r, n: list(r.csv_batches(n, 2))),
    ("count_csv_rows", "csv", lambda r, n: r.count_csv_rows(n)),
    ("iter_tsv", "tsv", lambda r, n: list(r.iter_tsv(n))),
    ("read_json", "json", lambda r, n: r.read_json(n)),
    ("iter_jsonl", "jsonl", lambda r, n: list(r.iter_jsonl(n))),
    ("iter_jsonl_nonblank", "jsonl", lambda r, n: list(r.iter_jsonl_nonblank(n))),
    ("read_jsonl", "jsonl", lambda r, n: r.read_jsonl(n)),
    ("jsonl_batches", "jsonl", lambda r, n: list(r.jsonl_batches(n, 2))),
]


def _populate(tmp):
    for kind, (small, big) in CONTENT.items():
        assert len(small) <= LIMIT < len(big), kind
        (tmp / ("small." + kind)).write_bytes(small)
        (tmp / ("big." + kind)).write_bytes(big)


def check_table(tmp):
    from datashelf import DataRoot, FileTooLargeError

    _populate(tmp)
    capped = DataRoot(tmp, config={"max_file_size": LIMIT})
    plain = DataRoot(tmp)
    none_cap = DataRoot(tmp, config={"max_file_size": None})
    failures = []
    for label, kind, call in ENTRY_POINTS:
        small, big = "small." + kind, "big." + kind
        try:
            expected = call(plain, small)
            got = call(capped, small)
            if got != expected:
                failures.append("%s: result under the cap changed: %r != %r" % (label, got, expected))
        except Exception as exc:  # noqa: BLE001
            failures.append("%s: file within the cap failed: %s: %s" % (label, type(exc).__name__, exc))
        try:
            call(capped, big)
        except FileTooLargeError as exc:
            if not isinstance(exc, ValueError):
                failures.append("%s: FileTooLargeError is not a ValueError" % label)
            if (exc.path, exc.size, exc.limit) != (big, len(CONTENT[kind][1]), LIMIT):
                failures.append(
                    "%s: attributes %r" % (label, (exc.path, exc.size, exc.limit))
                )
        except Exception as exc:  # noqa: BLE001
            failures.append("%s: oversized file raised %s: %s" % (label, type(exc).__name__, exc))
        else:
            failures.append("%s: oversized file was not refused" % label)
        for unlimited in (plain, none_cap):
            try:
                if call(unlimited, big) != call(plain, big):
                    failures.append("%s: uncapped result differs" % label)
            except Exception as exc:  # noqa: BLE001
                failures.append("%s: uncapped root failed: %s: %s" % (label, type(exc).__name__, exc))
    assert not failures, "\n".join(failures)


def check_boundary_and_errors(tmp):
    from datashelf import DataRoot, FileTooLargeError, RootEscapeError, SymlinkPolicyError

    (tmp / "exact.bin").write_bytes(b"x" * LIMIT)
    (tmp / "over.bin").write_bytes(b"x" * (LIMIT + 1))
    (tmp / "empty.bin").write_bytes(b"")
    (tmp / "one.bin").write_bytes(b"y")
    root = DataRoot(tmp, config={"max_file_size": LIMIT})

    assert root.read_bytes("exact.bin") == b"x" * LIMIT
    assert root.digest("exact.bin")
    for call in (root.read_bytes, root.read_text, root.digest, root.line_count, root.file_summary):
        try:
            call("over.bin")
        except FileTooLargeError as exc:
            assert (exc.size, exc.limit) == (LIMIT + 1, LIMIT)
        else:
            raise AssertionError("over.bin was not refused by %s" % call.__name__)

    zero = DataRoot(tmp, config={"max_file_size": 0})
    assert zero.read_bytes("empty.bin") == b""
    assert zero.read_text("empty.bin") == ""
    for name in ("one.bin",):
        try:
            zero.read_bytes(name)
        except FileTooLargeError as exc:
            assert exc.limit == 0 and exc.size == 1
        else:
            raise AssertionError("cap 0 must refuse a one-byte file")

    # Pathlike arguments are reported as text.
    try:
        root.read_bytes(Path("over.bin"))
    except FileTooLargeError as exc:
        assert exc.path == "over.bin"
    else:
        raise AssertionError("pathlike oversized file was not refused")

    # Failure ordering: resolve errors, missing file, then size.
    os.symlink(tmp / "over.bin", tmp / "link.bin")
    for call in (root.read_bytes, root.read_text, root.digest, root.file_summary):
        for name, exc_type in (
            ("missing.bin", FileNotFoundError),
            ("../outside.bin", RootEscapeError),
            ("link.bin", SymlinkPolicyError),
        ):
            try:
                call(name)
            except exc_type:
                pass
            except Exception as exc:  # noqa: BLE001
                raise AssertionError(
                    "%s(%r): expected %s, got %s" % (call.__name__, name, exc_type.__name__, type(exc).__name__)
                )
            else:
                raise AssertionError("%s(%r) did not raise" % (call.__name__, name))

    # An inside symlink is measured by its target.
    inside = DataRoot(tmp, symlinks="inside", config={"max_file_size": LIMIT})
    try:
        inside.read_bytes("link.bin")
    except FileTooLargeError as exc:
        assert exc.path == "link.bin" and exc.size == LIMIT + 1
    else:
        raise AssertionError("inside symlink to an oversized file was not refused")
    os.symlink(tmp / "exact.bin", tmp / "ok-link.bin")
    assert inside.read_bytes("ok-link.bin") == b"x" * LIMIT


def check_not_content_operations(tmp):
    from datashelf import DataRoot

    (tmp / "big.bin").write_bytes(b"z" * 500)
    root = DataRoot(tmp, config={"max_file_size": 8})
    assert root.resolve("big.bin") == tmp.resolve() / "big.bin"
    assert root.metadata("big.bin") == {"path": "big.bin", "size": 500, "kind": "file"}
    assert root.file_uri("big.bin") == (tmp / "big.bin").resolve().as_uri()


def check_batches_and_lazy_iteration(tmp):
    from datashelf import DataRoot, FileTooLargeError

    (tmp / "a.txt").write_bytes(b"A\n")
    (tmp / "b.txt").write_bytes(b"B" * 100)
    root = DataRoot(tmp, config={"max_file_size": 10})

    assert root.read_many(["a.txt", "a.txt", "a.txt"]) == [("a.txt", b"A\n")] * 3
    assert [x["path"] for x in root.file_summaries(["a.txt", "a.txt"])] == ["a.txt", "a.txt"]
    for batch in (root.read_many, root.read_many_bytes, root.read_many_text, root.file_summaries, root.build_manifest):
        try:
            batch(["a.txt", "b.txt", "a.txt"])
        except FileTooLargeError as exc:
            assert exc.path == "b.txt"
        else:
            raise AssertionError("%s did not stop at the oversized entry" % batch.__name__)
    # Mismatch reporting must not swallow the refusal.
    good = root.build_manifest(["a.txt"])
    assert root.verify_manifest(good) == []
    try:
        root.verify_manifest(good + [{"path": "b.txt", "size": 100, "sha256": "0" * 64}])
    except FileTooLargeError:
        pass
    else:
        raise AssertionError("verify_manifest reported an oversized file instead of raising")

    # Lazy iterators refuse when iteration begins, not when they are created.
    gen = root.iter_lines("b.txt")
    try:
        next(gen)
    except FileTooLargeError:
        pass
    else:
        raise AssertionError("iter_lines did not refuse an oversized file")


def check_config_validation(tmp):
    from datashelf import DataRoot

    for bad in (-1, True, False, 1.5, "10", [4], 10**3 * 1.0):
        try:
            DataRoot(tmp, config={"max_file_size": bad})
        except ValueError:
            pass
        else:
            raise AssertionError("max_file_size=%r was accepted" % (bad,))
    for good in (None, 0, 1, 10**9):
        root = DataRoot(tmp, config={"max_file_size": good, "encoding": "latin-1"})
        assert root.config == {"max_file_size": good, "encoding": "latin-1"}
    assert DataRoot(tmp).config == {}


def check_encoding_default_still_applies(tmp):
    from datashelf import DataRoot, FileTooLargeError

    (tmp / "latin.txt").write_bytes("caf\xe9".encode("latin-1"))
    (tmp / "latin-big.txt").write_bytes(b"caf\xe9" * 40)
    root = DataRoot(tmp, config={"encoding": "latin-1", "max_file_size": 16})
    assert root.read_text("latin.txt") == "caf\xe9"
    assert root.read_many_text(["latin.txt"]) == [("latin.txt", "caf\xe9")]
    try:
        root.read_text("latin-big.txt")
    except FileTooLargeError:
        pass
    else:
        raise AssertionError("oversized latin-1 file was not refused")


def main():
    cases = (
        check_table,
        check_boundary_and_errors,
        check_not_content_operations,
        check_batches_and_lazy_iteration,
        check_config_validation,
        check_encoding_default_still_applies,
    )
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="datashelf-f1-") as td:
            try:
                case(Path(td))
            except AssertionError as exc:
                raise AssertionError("%s: %s" % (case.__name__, exc))
    print("future-1: ok")


if __name__ == "__main__":
    main()
