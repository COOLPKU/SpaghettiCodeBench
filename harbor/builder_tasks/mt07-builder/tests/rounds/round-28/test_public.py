def test_round_28_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'v': 1}, {'v': 2}, {'v': 3}])
    calls = []
    match = fluxslice.TableList([t]).find_record(lambda r: calls.append(r['v']) or r['v'] == 2)
    assert match is t.records[1] and calls == [1, 2]
    sentinel = object()
    assert fluxslice.TableList().find_record(lambda r: True, sentinel) is sentinel
