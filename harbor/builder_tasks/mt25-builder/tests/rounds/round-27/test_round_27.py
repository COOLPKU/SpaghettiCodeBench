import pytest



def test_preview_hashes_include_sha256_and_null_for_nonfiles(repository, put_file):
    import hashlib
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a", b"abc"); put("d/b")
    records = tracker.add(["a"], preview=True, preview_hashes=True)
    assert len(records) == 1 and records[0]["path"] == "a"
    digest = hashlib.sha256(b"abc").hexdigest()
    hash_keys = [key for key, value in records[0].items() if value == digest]
    assert hash_keys
    directories = tracker.add(["d"], preview=True, preview_hashes=True, directories_only=True)
    assert len(directories) == 1 and directories[0]["path"] == "d"
    assert all(directories[0][key] is None for key in hash_keys)
    assert not (root / ".track").exists()
