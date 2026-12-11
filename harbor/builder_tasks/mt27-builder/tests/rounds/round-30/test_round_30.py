def test_round_30():
    from channelkit import dephasing_channel, is_trace_nonincreasing
    assert is_trace_nonincreasing([[[0.5]]])
    assert not is_trace_nonincreasing([[[2]]])
    assert is_trace_nonincreasing(dephasing_channel(2))
    assert not is_trace_nonincreasing([[[1, 1], [0, 1]]])
