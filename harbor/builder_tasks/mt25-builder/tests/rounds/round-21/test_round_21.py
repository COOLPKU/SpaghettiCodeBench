import pytest



def test_text_manifest_supplies_targets(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a"); put("b")
    (root/"list.txt").write_text("# comment\na\nb\n", encoding="utf-8")
    assert [r["path"] for r in tracker.add([], manifest="list.txt")] == ["a", "b"]
