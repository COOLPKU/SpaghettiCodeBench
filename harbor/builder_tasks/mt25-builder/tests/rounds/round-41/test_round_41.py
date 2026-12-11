import pytest



def test_unchanged_add_preserves_stage_and_cache_bytes(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a",b"stable"); first=tracker.add(["a"]); stage=root/".track/stages/a.json"; cache=root/".track/cache"/first[0]["digest"]; old=(stage.read_bytes(),cache.read_bytes())
    second=tracker.add(["a"])
    assert second == first and (stage.read_bytes(),cache.read_bytes()) == old
