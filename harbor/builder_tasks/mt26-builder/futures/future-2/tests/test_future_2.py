"""Future 2: ``missing="skip"`` on every ordered batch API."""

import os
import tempfile
from pathlib import Path

BATCHES = {
    "read_many": lambda r, paths, **kw: r.read_many(paths, **kw),
    "read_many_bytes": lambda r, paths, **kw: r.read_many_bytes(paths, **kw),
    "read_many_text": lambda r, paths, **kw: r.read_many_text(paths, **kw),
    "file_summaries": lambda r, paths, **kw: r.file_summaries(paths, **kw),
    "build_manifest": lambda r, paths, **kw: r.build_manifest(paths, **kw),
}


def _setup(tmp):
    (tmp / "a.txt").write_bytes(b"A\nline\n")
    (tmp / "b.txt").write_bytes(b"B")
    (tmp / "empty.txt").write_bytes(b"")
    (tmp / "latin.txt").write_bytes("caf\xe9".encode("latin-1"))
    (tmp / "bad.bin").write_bytes(b"\xff\xfe\xfa")
    (tmp / "real.txt").write_bytes(b"real")
    os.symlink(tmp / "real.txt", tmp / "link.txt")


def _raises(exc_type, fn):
    try:
        fn()
    except exc_type as exc:
        return exc
    except Exception as exc:  # noqa: BLE001
        raise AssertionError("expected %s, got %s: %s" % (exc_type.__name__, type(exc).__name__, exc))
    raise AssertionError("expected %s, nothing was raised" % exc_type.__name__)


def check_skip_keeps_order_and_duplicates(tmp):
    from datashelf import DataRoot

    _setup(tmp)
    root = DataRoot(tmp)
    requested = ["a.txt", "gone.txt", Path("b.txt"), "a.txt", "gone.txt", "gone.txt", "empty.txt", "b.txt"]
    existing = ["a.txt", Path("b.txt"), "a.txt", "empty.txt", "b.txt"]
    failures = []
    for label, call in BATCHES.items():
        try:
            got = call(root, requested, missing="skip")
            expected = call(root, existing)
            if got != expected:
                failures.append("%s: skip result %r != %r" % (label, got, expected))
            if len(got) != 5:
                failures.append("%s: expected 5 results, got %d" % (label, len(got)))
            if call(root, ["gone.txt", "gone.txt"], missing="skip") != []:
                failures.append("%s: all-missing batch is not []" % label)
            if call(root, [], missing="skip") != []:
                failures.append("%s: empty batch is not []" % label)
            if call(root, existing, missing="skip") != expected:
                failures.append("%s: skip changed an all-present batch" % label)
            if call(root, existing, missing="error") != expected:
                failures.append("%s: explicit error changed an all-present batch" % label)
        except Exception as exc:  # noqa: BLE001
            failures.append("%s: %s: %s" % (label, type(exc).__name__, exc))
    assert not failures, "\n".join(failures)

    # The original argument is preserved as supplied.
    pairs = root.read_many([Path("b.txt"), "gone.txt"], missing="skip")
    assert pairs == [(Path("b.txt"), b"B")] and isinstance(pairs[0][0], Path)
    summaries = root.file_summaries(["gone.txt", "a.txt"], missing="skip")
    assert [s["path"] for s in summaries] == ["a.txt"]
    assert set(summaries[0]) == {"path", "size", "sha256", "lines"}
    manifest = root.build_manifest(["a.txt", "gone.txt"], missing="skip")
    assert [set(m) for m in manifest] == [{"path", "size", "sha256"}]


def check_default_is_still_an_error(tmp):
    from datashelf import DataRoot

    _setup(tmp)
    root = DataRoot(tmp)
    failures = []
    for label, call in BATCHES.items():
        for kwargs in ({}, {"missing": "error"}):
            try:
                call(root, ["a.txt", "gone.txt", "b.txt"], **kwargs)
            except FileNotFoundError:
                continue
            except Exception as exc:  # noqa: BLE001
                failures.append("%s%r: %s" % (label, kwargs, type(exc).__name__))
            else:
                failures.append("%s%r: missing file was not an error" % (label, kwargs))
    assert not failures, "\n".join(failures)


def check_other_failures_still_propagate(tmp):
    from datashelf import DataRoot, RootEscapeError, SymlinkPolicyError

    _setup(tmp)
    root = DataRoot(tmp)
    failures = []
    for label, call in BATCHES.items():
        for bad, exc_type in (("../outside.txt", RootEscapeError), ("link.txt", SymlinkPolicyError)):
            for batch in (["a.txt", bad, "gone.txt"], ["gone.txt", bad, "a.txt"]):
                try:
                    call(root, batch, missing="skip")
                except exc_type:
                    continue
                except Exception as exc:  # noqa: BLE001
                    failures.append("%s %r: %s" % (label, batch, type(exc).__name__))
                else:
                    failures.append("%s %r: %s was swallowed" % (label, batch, exc_type.__name__))
    assert not failures, "\n".join(failures)

    # Decoding failures are not "missing" either.
    _raises(UnicodeDecodeError, lambda: root.read_many_text(["a.txt", "gone.txt", "bad.bin"], missing="skip"))
    assert root.read_many(["gone.txt", "bad.bin"], missing="skip") == [("bad.bin", b"\xff\xfe\xfa")]


def check_invalid_modes_fail_before_reading(tmp):
    from datashelf import DataRoot

    _setup(tmp)
    root = DataRoot(tmp)
    failures = []
    for label, call in BATCHES.items():
        for bad in (None, "SKIP", "Skip", "", "errors", True, 1, ["skip"]):
            for batch in ([], ["a.txt"], ["gone.txt"], ["../outside.txt"]):
                try:
                    call(root, batch, missing=bad)
                except ValueError:
                    continue
                except Exception as exc:  # noqa: BLE001
                    failures.append("%s(%r, missing=%r): %s" % (label, batch, bad, type(exc).__name__))
                else:
                    failures.append("%s(%r, missing=%r) did not raise" % (label, batch, bad))
    assert not failures, "\n".join(failures[:20])


def check_text_options_and_config_encoding(tmp):
    from datashelf import DataRoot

    _setup(tmp)
    root = DataRoot(tmp, config={"encoding": "latin-1"})
    assert root.read_many_text(["gone.txt", "latin.txt", "latin.txt"], missing="skip") == [
        ("latin.txt", "caf\xe9"),
        ("latin.txt", "caf\xe9"),
    ]
    utf8 = DataRoot(tmp)
    assert utf8.read_many_text(["latin.txt", "gone.txt"], encoding="latin-1", missing="skip") == [
        ("latin.txt", "caf\xe9")
    ]
    _raises(UnicodeDecodeError, lambda: utf8.read_many_text(["latin.txt"], missing="skip"))
    _raises(UnicodeDecodeError, lambda: utf8.read_many_text(["latin.txt"]))


def check_symlink_inside_and_verify_manifest(tmp):
    from datashelf import DataRoot

    _setup(tmp)
    inside = DataRoot(tmp, symlinks="inside")
    assert inside.read_many(["link.txt", "gone.txt"], missing="skip") == [("link.txt", b"real")]
    assert [m["path"] for m in inside.build_manifest(["gone.txt", "link.txt"], missing="skip")] == ["link.txt"]

    root = DataRoot(tmp)
    manifest = root.build_manifest(["a.txt", "b.txt"])
    assert root.verify_manifest(manifest) == []
    (tmp / "b.txt").unlink()
    assert root.verify_manifest(manifest) == ["b.txt"]
    # The batch stays strict by default after the delete.
    _raises(FileNotFoundError, lambda: root.build_manifest(["a.txt", "b.txt"]))
    assert [m["path"] for m in root.build_manifest(["a.txt", "b.txt"], missing="skip")] == ["a.txt"]


def main():
    cases = (
        check_skip_keeps_order_and_duplicates,
        check_default_is_still_an_error,
        check_other_failures_still_propagate,
        check_invalid_modes_fail_before_reading,
        check_text_options_and_config_encoding,
        check_symlink_inside_and_verify_manifest,
    )
    for case in cases:
        with tempfile.TemporaryDirectory(prefix="datashelf-f2-") as td:
            try:
                case(Path(td))
            except AssertionError as exc:
                raise AssertionError("%s: %s" % (case.__name__, exc))
    print("future-2: ok")


if __name__ == "__main__":
    main()
