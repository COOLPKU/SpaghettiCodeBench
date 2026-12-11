def test_merge_sequence_empty():
    from stackprofile import merge_profile_sequence
    assert merge_profile_sequence([])["samples"]==[]
