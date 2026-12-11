import pytest



def test_stage_record_has_versioned_schema(repository, put_file):
    import json
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a", b"abc")
    tracker.add(["a"]); rec=json.loads((root/".track/stages/a.json").read_text())
    assert rec["version"] == 1 and rec["path"] == "a" and rec["size"] == 3
    assert "sha256" in rec.values()
