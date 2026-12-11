import pytest



def test_duplicate_targets_create_one_record(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a")
    assert [r["path"] for r in tracker.add(["a", "a"])] == ["a"]
