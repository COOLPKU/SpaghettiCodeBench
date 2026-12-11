import pytest



def test_rollback_preflights_all_selected_paths(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a",b"old"); put("b",b"old"); tracker.add(["a","b"]); put("a",b"new"); put("b",b"new"); tracker.add(["a","b"]); (root/".track/cache"/"missing").unlink(missing_ok=True)
    # A missing retained cache must prevent a partial multi-path restore.
    import json
    stage=json.loads((root/".track/snapshots/b.json").read_text()); (root/".track/cache"/stage["digest"]).unlink()
    before=[(root/x).read_bytes() for x in ("a","b")]
    with pytest.raises(Exception): tracker.rollback(["a","b"])
    assert [(root/x).read_bytes() for x in ("a","b")] == before
