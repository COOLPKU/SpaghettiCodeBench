import pytest



def test_directory_expands_to_sorted_regular_files(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content)
    put("data/z.txt"); put("data/a.txt")
    assert [x["path"] for x in tracker.add(["data"])] == ["data/a.txt", "data/z.txt"]
