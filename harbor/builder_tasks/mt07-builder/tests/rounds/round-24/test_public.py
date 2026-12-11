def test_round_24_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'v': 2}, {'v': 5}])
    calls = []
    q = t.map_records(lambda r: calls.append(r['v']) or {'v': r['v'] * 2})
    assert calls == [2, 5]
    assert [r['v'] for r in q.records] == [4, 10]
    assert [r['v'] for r in t.records] == [2, 5]
