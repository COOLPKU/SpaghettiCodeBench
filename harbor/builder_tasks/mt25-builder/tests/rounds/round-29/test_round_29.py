import pytest



def test_summary_manifest_has_preview_aggregate(repository, put_file):
    import json
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a", b"abc")
    tracker.add(["a"], preview=True, summary_manifest="summary.json")
    report=json.loads((root/"summary.json").read_text())
    assert report["count"] == 1 and report["total_bytes"] == 3 and report["stages"] == []
