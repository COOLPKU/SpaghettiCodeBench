import pytest



def test_add_creates_stage_and_sha256_cache(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content)
    put("a.txt", b"abc")
    record = tracker.add(["a.txt"])[0]
    assert record["path"] == "a.txt"
    digest = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    assert digest in record.values()
    assert (root / ".track/stages/a.txt.json").is_file()
    assert (root / ".track/cache" / digest).read_bytes() == b"abc"
