import pytest



def test_exclude_extensions_are_literal_and_case_sensitive(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a.tmp"); put("b.TMP"); put("c.csv")
    assert tracker.add(["."], exclude_extensions=[".tmp"], preview=True) == ["b.TMP", "c.csv"]
