import pytest



def test_suffix_is_literal_and_case_sensitive(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a.csv"); put("b.txt")
    assert [r["path"] for r in tracker.add(["."], suffixes=[".csv"])] == ["a.csv"]
