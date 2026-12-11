import pytest



def test_json_manifest_named_key(repository, put_file):
    import json
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("data/a")
    (root/"list.json").write_text(json.dumps({"inputs":["a"]}))
    assert [r["path"] for r in tracker.add([], manifest="list.json", manifest_format="json", manifest_json_key="inputs", manifest_root="data")] == ["data/a"]
