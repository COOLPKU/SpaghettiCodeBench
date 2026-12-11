def test_aggregators_reject_invalid_paths():
    import pytest
    from stackprofile import aggregate_stacks
    with pytest.raises(ValueError): aggregate_stacks([[]])
