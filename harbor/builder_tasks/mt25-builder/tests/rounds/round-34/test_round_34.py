import pytest



def test_rollback_restores_single_previous_version(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a",b"old"); tracker.add(["a"]); put("a",b"new"); tracker.add(["a"])
    assert tracker.rollback(["a"]) == ["a"]
    assert (root/"a").read_bytes() == b"old"
