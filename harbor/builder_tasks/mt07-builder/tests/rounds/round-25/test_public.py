def test_round_25_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'v': 2}, {'v': 5}, {'v': 1}])
    assert [r['v'] for r in t.difference('v').records] == [3, -4]
    assert [r['v'] for r in t.difference('v', non_negative=True).records] == [3, None]
    assert [r['v'] for r in t.records] == [2, 5, 1]
