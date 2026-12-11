import pytest



def test_total_byte_budget_is_preflighted(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a",b"12"); put("b",b"34")
    with pytest.raises(Exception): tracker.add(["a","b"], max_total_bytes=3)
    assert not (root/".track").exists()
