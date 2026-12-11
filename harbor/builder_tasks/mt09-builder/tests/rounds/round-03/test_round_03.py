def test_aggregate_frames_counts_occurrences():
    from stackprofile import aggregate_frames
    assert aggregate_frames([["a","b"],["a"]]) == {"a":2,"b":1}
