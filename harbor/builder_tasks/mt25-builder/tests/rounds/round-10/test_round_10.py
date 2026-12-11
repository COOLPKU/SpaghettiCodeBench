import pytest



def test_directories_only_selects_directory_itself(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a"); put("d/b")
    records = tracker.add(["a", "d"], directories_only=True)
    assert records == ["d"]
    assert not (root / ".track").exists()
    with pytest.raises(ValueError):
        tracker.add(["a", "d"], files_only=True, directories_only=True)
