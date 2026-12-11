import pytest



def test_exclude_hidden_drops_hidden_descendants(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put(".secret"); put("visible/.inner/x"); put("visible/ok")
    assert tracker.add(["."], exclude_hidden=True, preview=True) == ["visible/ok"]
