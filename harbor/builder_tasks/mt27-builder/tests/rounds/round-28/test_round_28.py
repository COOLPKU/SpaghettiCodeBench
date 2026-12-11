def test_round_28():
    from channelkit import basis_matrix, apply_kraus, tensor_kraus
    ops = tensor_kraus([[[1, 0], [0, 1]]], [[[0, 1], [1, 0]]])
    assert ops[0] == [[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]
    assert apply_kraus(basis_matrix(4, 4, 0, 0), ops) == basis_matrix(4, 4, 1, 1)
    try: tensor_kraus([], [[[1]]])
    except ValueError: pass
    else: assert False
