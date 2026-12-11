import pytest



def test_limit_follows_offset(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); [put(x) for x in "abc"]
    assert [r["path"] for r in tracker.add(["a", "b", "c"], target_offset=1, target_limit=1)] == ["b"]
