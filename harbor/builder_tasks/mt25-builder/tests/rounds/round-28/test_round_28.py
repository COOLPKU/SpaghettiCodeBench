import pytest



def test_selection_manifest_records_final_targets_atomically(repository, put_file):
    import json
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a")
    tracker.add(["a"], preview=True, selection_manifest="selected.json")
    assert json.loads((root/"selected.json").read_text()) == {"targets":["a"]}
