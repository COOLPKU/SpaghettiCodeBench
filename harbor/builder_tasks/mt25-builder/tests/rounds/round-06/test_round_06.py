import pytest



def test_include_then_exclude_globs(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a.csv"); put("b.txt"); put("tmp/c.csv")
    got = tracker.add(["."], include=["*.csv"], exclude=["tmp/*"])
    assert [record["path"] for record in got] == ["a.csv"]
