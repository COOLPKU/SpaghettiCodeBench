def test_round_16():
    from channelkit import dephasing_channel, require_trace_preserving
    assert require_trace_preserving(dephasing_channel(2))
    try: require_trace_preserving([[[1, 0], [0, 0]]])
    except ValueError: pass
    else: assert False
    try: require_trace_preserving([[[2.0]]])
    except ValueError: pass
    else: assert False
