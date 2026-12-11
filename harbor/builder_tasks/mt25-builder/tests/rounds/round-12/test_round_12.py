import pytest



def test_minimum_size_is_inclusive(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("one", b"x"); put("two", b"xy")
    assert [r["path"] for r in tracker.add(["one", "two"], min_bytes=2)] == ["two"]
