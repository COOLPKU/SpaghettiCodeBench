import pytest



def test_changed_add_retains_previous_snapshot(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a",b"old"); tracker.add(["a"]); put("a",b"new"); tracker.add(["a"])
    snap=root/".track/snapshots/a.json"
    assert snap.is_file() and tracker.status()[0]["status"] == "clean"
