def test_round_05():
    from channelkit import tensor_product
    assert tensor_product([[1, 2]], [[3], [4]]) == [[3, 6], [4, 8]]
    assert tensor_product([[1, 0], [0, 1]], [[0, 1], [1, 0]]) == [[0, 1, 0, 0], [1, 0, 0, 0], [0, 0, 0, 1], [0, 0, 1, 0]]
    try: tensor_product([], [[1]])
    except ValueError: pass
    else: assert False
