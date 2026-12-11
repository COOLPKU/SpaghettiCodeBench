import pytest



def test_require_matches_rejects_empty_selection(repository, put_file):
    from localtrack import SelectionError
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a")
    with pytest.raises(SelectionError): tracker.add(["a"], target_limit=0, require_matches=True)
    assert not (root / ".track").exists()
