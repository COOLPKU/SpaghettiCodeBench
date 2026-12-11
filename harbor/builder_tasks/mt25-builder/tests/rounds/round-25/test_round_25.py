import pytest



def test_preview_returns_paths_without_mutation(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a")
    assert tracker.add(["a"], preview=True) == ["a"]
    assert not (root/".track").exists()
