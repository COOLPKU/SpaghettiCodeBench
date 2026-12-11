import pytest



def test_json_manifest_requires_array_of_strings(repository, put_file):
    import json
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a")
    (root/"list.json").write_text(json.dumps(["a"]))
    assert [r["path"] for r in tracker.add([], manifest="list.json", manifest_format="json")] == ["a"]
    (root/"bad.json").write_text(json.dumps({"targets":["a"]}))
    with pytest.raises(Exception): tracker.add([], manifest="bad.json", manifest_format="json")
