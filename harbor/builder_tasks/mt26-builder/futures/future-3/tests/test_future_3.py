"""Future 3: optional percent-encoded file URI fragment."""

import os
import tempfile
from pathlib import Path

from datashelf import DataRoot, RootEscapeError, SymlinkPolicyError


def expect(exc_type, fn, *args, **kwargs):
    try:
        fn(*args, **kwargs)
    except exc_type as exc:
        return exc
    except Exception as exc:  # noqa: BLE001 - report the unexpected type
        raise AssertionError(
            "expected %s, got %s: %s" % (exc_type.__name__, type(exc).__name__, exc)
        )
    raise AssertionError("expected %s, nothing was raised" % exc_type.__name__)


def test_default_uri_is_unchanged(tmp):
    target = tmp / "data file.csv"
    target.write_bytes(b"id,name\n1,Ada\n")
    root = DataRoot(tmp)
    canonical = target.resolve().as_uri()

    assert root.file_uri("data file.csv") == canonical
    assert root.file_uri("data file.csv", fragment=None) == canonical
    assert canonical.endswith("data%20file.csv")
    assert "#" not in canonical


def test_fragment_is_percent_encoded_after_the_hash(tmp):
    (tmp / "data.csv").write_bytes(b"id,name\n")
    root = DataRoot(tmp)
    base = (tmp / "data.csv").resolve().as_uri()

    assert root.file_uri("data.csv", fragment="row=2") == base + "#row=2"
    assert root.file_uri("data.csv", fragment="row 2/é") == base + "#row%202/%C3%A9"
    assert root.file_uri("data.csv", fragment="a b#c%d") == base + "#a%20b%23c%25d"
    assert root.file_uri("data.csv", fragment="?q=1&x=2") == base + "#?q=1&x=2"


def test_fragment_does_not_change_the_path_portion(tmp):
    (tmp / "plain.csv").write_bytes(b"x")
    root = DataRoot(tmp)
    base = root.file_uri("plain.csv")

    with_fragment = root.file_uri("plain.csv", fragment="a/b")
    assert with_fragment == base + "#a/b"
    assert with_fragment.startswith(base + "#")
    assert with_fragment.split("#", 1)[0] == base


def test_invalid_fragments_are_rejected(tmp):
    (tmp / "data.csv").write_bytes(b"x")
    root = DataRoot(tmp)

    empty = expect(ValueError, root.file_uri, "data.csv", fragment="")
    assert not isinstance(empty, TypeError)
    expect(TypeError, root.file_uri, "data.csv", fragment=3)
    expect(TypeError, root.file_uri, "data.csv", fragment=b"row")


def test_target_errors_win_over_the_fragment(tmp):
    (tmp / "sub").mkdir()
    os.symlink(tmp / "sub", tmp / "link")
    root = DataRoot(tmp)

    expect(FileNotFoundError, root.file_uri, "missing.csv", fragment="row=1")
    expect(FileNotFoundError, root.file_uri, "sub", fragment="row=1")
    expect(RootEscapeError, root.file_uri, "../outside.csv", fragment="row=1")
    expect(SymlinkPolicyError, root.file_uri, "link", fragment="row=1")

    # An invalid or empty fragment must not pre-empt target validation.
    expect(FileNotFoundError, root.file_uri, "missing.csv", fragment="")
    expect(FileNotFoundError, root.file_uri, "missing.csv", fragment=3)
    expect(FileNotFoundError, root.file_uri, "sub", fragment="")
    expect(RootEscapeError, root.file_uri, "../outside.csv", fragment="")
    expect(RootEscapeError, root.file_uri, "../outside.csv", fragment=b"row")
    expect(SymlinkPolicyError, root.file_uri, "link", fragment="")
    expect(SymlinkPolicyError, root.file_uri, "link", fragment=3)


def test_existing_uri_and_reads_still_work(tmp):
    (tmp / "data.csv").write_bytes(b"id,name\n")
    (tmp / "data.bin").write_bytes(b"abc")
    root = DataRoot(tmp, config={"encoding": "utf-8"})

    assert root.file_uri("data.csv") == (tmp / "data.csv").resolve().as_uri()
    assert root.read_text("data.csv") == "id,name\n"
    assert root.read_bytes("data.bin") == b"abc"
    assert root.resolve("data.bin") == tmp.resolve() / "data.bin"
    assert root.metadata("data.bin")["size"] == 3


def main():
    for case in (
        test_default_uri_is_unchanged,
        test_fragment_is_percent_encoded_after_the_hash,
        test_fragment_does_not_change_the_path_portion,
        test_invalid_fragments_are_rejected,
        test_target_errors_win_over_the_fragment,
        test_existing_uri_and_reads_still_work,
    ):
        with tempfile.TemporaryDirectory(prefix="datashelf-f3-") as td:
            case(Path(td))
    print("future-3: ok")


if __name__ == "__main__":
    main()
