def test_round_27_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'v': 1}, {'v': 2}])
    first = t.records[0]
    tables = fluxslice.TableList([t])
    records = tables.iter_records()
    empty = fluxslice.FluxTable.from_records([])
    tables.append(empty)
    assert next(records) is first
    assert next(records) is t.records[1]
