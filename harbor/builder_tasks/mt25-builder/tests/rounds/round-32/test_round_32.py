import pytest



def test_status_distinguishes_clean_changed_missing(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a",b"a"); put("b",b"b"); put("c",b"c"); tracker.add(["a","b","c"]); put("b",b"changed"); (root/"c").unlink()
    states={r["path"]:r["status"] for r in tracker.status()}
    assert states == {"a":"clean", "b":"changed", "c":"missing"}
