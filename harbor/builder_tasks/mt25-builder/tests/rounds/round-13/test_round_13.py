import pytest



def test_maximum_size_is_inclusive(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("zero", b""); put("one", b"x")
    assert [r["path"] for r in tracker.add(["zero", "one"], max_bytes=0)] == ["zero"]
