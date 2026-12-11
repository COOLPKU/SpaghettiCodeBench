def test_round_29_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'v': 3}, {'v': None}, {'v': 3}, {'v': 0}, {'v': 2}, {}])
    result = fluxslice.TableList([t]).distinct_values('v')
    assert result == [3, None, 0, 2]
    result.append(9)
    assert [r.values.get('v') for r in t.records] == [3, None, 3, 0, 2, None]
