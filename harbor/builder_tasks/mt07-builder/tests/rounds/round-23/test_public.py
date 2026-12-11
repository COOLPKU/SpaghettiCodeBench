def test_round_23_public_behavior():
    import fluxslice
    tables = fluxslice.TableList.from_csv('a,b\n"x, y","line1\nline2"\n\nq,r\n')
    assert len(tables) == 1
    assert [r.row for r in tables[0].records] == [['x, y', 'line1\nline2'], ['q', 'r']]
    assert len(fluxslice.TableList.from_csv('')) == 0
