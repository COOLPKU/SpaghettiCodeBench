import pytest



def test_outside_symlink_is_rejected_before_mutation(repository, tmp_path):
    from localtrack import PathError
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    outside = tmp_path.parent / "outside-mt25.txt"; outside.write_text("secret")
    (root / "escape").symlink_to(outside)
    with pytest.raises(PathError): tracker.add(["escape"])
    assert not (root / ".track").exists()
