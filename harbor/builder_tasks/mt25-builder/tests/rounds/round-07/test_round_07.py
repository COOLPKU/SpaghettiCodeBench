import pytest



def test_prefix_uses_component_boundaries(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("data/a"); put("database/b")
    assert [r["path"] for r in tracker.add(["."], target_prefix="data")] == ["data/a"]
