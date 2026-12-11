import pytest



def test_sort_targets_is_optional(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("z"); put("a")
    assert [r["path"] for r in tracker.add(["z", "a"], sort_targets=True)] == ["a", "z"]
