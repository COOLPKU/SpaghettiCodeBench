def test_round_27():
    from channelkit import apply_kraus, compose_kraus
    a, b = [[[0, 1], [1, 0]]], [[[1, 0], [0, 1]]]
    assert apply_kraus([[1, 0], [0, 0]], compose_kraus(a, b)) == [[0, 0], [0, 1]]
    assert len(compose_kraus(a, a)) == 1
    try: compose_kraus([[[1, 0]]], [[[1, 0], [0, 1], [0, 0]]])
    except ValueError: pass
    else: assert False
