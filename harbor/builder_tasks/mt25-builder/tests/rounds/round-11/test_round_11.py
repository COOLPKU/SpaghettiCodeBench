import pytest



def test_skip_missing_is_opt_in(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a")
    assert [r["path"] for r in tracker.add(["gone", "a"], skip_missing=True)] == ["a"]
