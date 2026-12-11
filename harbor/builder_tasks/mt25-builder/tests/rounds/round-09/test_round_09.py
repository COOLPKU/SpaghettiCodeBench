import pytest



def test_files_only_drops_directories(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a"); put("d/b")
    assert [r["path"] for r in tracker.add(["a", "d"], files_only=True)] == ["a"]
