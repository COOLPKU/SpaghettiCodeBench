def test_round_22_public_behavior():
    import fluxslice
    t = fluxslice.FluxTable.from_records([{'a': 'x,\ny', 'b': None}, {'a': 'q"r', 'b': 0}])
    result = fluxslice.TableList([t]).to_csv()
    assert result.endswith('\n') and not result.endswith('\r\n')
    assert list(__import__('csv').reader(result.splitlines(keepends=True))) == [['a', 'b'], ['x,\ny', ''], ['q"r', '0']]
    assert fluxslice.TableList().to_csv(columns=['a', 'missing']) == 'a,missing\n'
