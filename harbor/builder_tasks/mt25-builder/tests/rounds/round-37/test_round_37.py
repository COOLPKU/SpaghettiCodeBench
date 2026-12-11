import pytest



def test_report_failure_preserves_existing_bytes(repository, put_file):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    put = lambda name, content=b"x": put_file(root, name, content); put("a")
    destination = root / "report.json"
    destination.mkdir()
    (destination / "keep").write_bytes(b"unchanged")
    before = {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()}
    with pytest.raises(OSError):
        tracker.add(["a"], preview=True, selection_manifest="report.json")
    assert destination.is_dir()
    assert {p.relative_to(root): p.read_bytes() for p in root.rglob("*") if p.is_file()} == before
    assert sorted(p.relative_to(root).as_posix() for p in root.rglob("*")) == ["a", "report.json", "report.json/keep"]
