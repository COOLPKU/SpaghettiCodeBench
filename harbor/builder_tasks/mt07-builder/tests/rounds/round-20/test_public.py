def test_round_20_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'v': 2}, {'v': None}, {'v': 4}])
    assert [t.aggregate('v', op) for op in ('count', 'sum', 'mean', 'min', 'max')] == [2, 6, 3, 2, 4]
    empty = fluxslice.FluxTable.from_records([{'v': None}])
    assert [empty.aggregate('v', op) for op in ('count', 'sum', 'min', 'max', 'mean')] == [0, 0, None, None, None]
