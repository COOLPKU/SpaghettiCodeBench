import pytest



def test_equal_contents_share_cache_object(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a", b"same"); put("b", b"same")
    tracker.add(["a", "b"]); assert len(list((root/".track/cache").iterdir())) == 1
