import pytest



def test_missing_target_fails_without_tracking_side_effects(repository):
    root = repository
    from localtrack import Tracker
    tracker = Tracker(root)
    with pytest.raises(ValueError): tracker.add(["gone"])
    assert not (root / ".track").exists()
