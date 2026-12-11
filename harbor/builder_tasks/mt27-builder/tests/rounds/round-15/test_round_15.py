def test_round_15():
    from channelkit import dephasing_channel, is_trace_preserving
    assert is_trace_preserving(dephasing_channel(2))
    assert not is_trace_preserving([[[1, 0], [0, 0]]])
    assert is_trace_preserving([[[1, 0], [0, 0.999999999999]]], 1e-9)
