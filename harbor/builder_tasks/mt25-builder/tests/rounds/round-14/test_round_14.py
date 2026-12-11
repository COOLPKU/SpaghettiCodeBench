import pytest



def test_modified_after_is_inclusive(repository, put_file):
    import os
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); a=put("a"); b=put("b")
    os.utime(a, (99,99)); os.utime(b, (100,100))
    assert [r["path"] for r in tracker.add(["a", "b"], modified_after=100)] == ["b"]
