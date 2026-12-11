import pytest



def test_manifest_root_scopes_relative_entries(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("data/a")
    (root/"list.txt").write_text("a\n")
    assert [r["path"] for r in tracker.add([], manifest="list.txt", manifest_root="data")] == ["data/a"]
