import pytest



def test_reverse_applies_after_sort(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a"); put("b"); put("c")
    assert [r["path"] for r in tracker.add(["c", "a", "b"], sort_targets=True, reverse_targets=True)] == ["c", "b", "a"]
