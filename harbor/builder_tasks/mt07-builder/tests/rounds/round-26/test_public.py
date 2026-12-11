def test_round_26_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'v': None}, {'v': 0}, {'v': None}, {'v': 2}, {'v': None}])
    assert [r['v'] for r in t.fill('v', 9).records] == [9, 0, 9, 2, 9]
    assert [r['v'] for r in t.fill('v', use_previous=True).records] == [None, 0, 0, 2, 2]
    assert [r['v'] for r in t.records] == [None, 0, None, 2, None]
