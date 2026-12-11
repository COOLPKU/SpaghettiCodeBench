def test_round_39():
    from channelkit import validate_probability
    assert validate_probability(0.25) == 0.25
    assert validate_probability(1) == 1.0
    for bad in (True, 1.2, -0.1, float("nan"), float("inf"), 1j):
        try: validate_probability(bad)
        except ValueError: pass
        else: assert False
