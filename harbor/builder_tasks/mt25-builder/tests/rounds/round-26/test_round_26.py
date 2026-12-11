import pytest



def test_preview_details_report_kind_and_size(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a", b"abc"); put("d/b")
    records = tracker.add(["a", "gone"], preview=True, preview_details=True, skip_missing=True)
    assert [{key: r[key] for key in ("path", "kind", "size")} for r in records] == [
        {"path": "a", "kind": "file", "size": 3},
    ]
    directories = tracker.add(["d"], preview=True, preview_details=True, directories_only=True)
    assert [{key: r[key] for key in ("path", "kind", "size")} for r in directories] == [
        {"path": "d", "kind": "directory", "size": None},
    ]
    assert not (root / ".track").exists()
