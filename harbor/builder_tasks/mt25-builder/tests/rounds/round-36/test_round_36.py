import pytest



def test_status_marks_missing_cache_without_repair(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a"); tracker.add(["a"]); stage=next((root/".track/cache").iterdir()); stage.unlink()
    rec=tracker.status()[0]
    assert rec["cache_missing"] is True and not stage.exists()
