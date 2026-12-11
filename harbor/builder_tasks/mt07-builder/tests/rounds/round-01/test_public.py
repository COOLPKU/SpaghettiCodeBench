def test_round_01_public_behavior():
    # Imports remain inside the test so a clean R0 package collects.
    from pathlib import Path
    from fluxslice import parse_flux_csv
    text = '#datatype,string,long,string\n#group,false,false,false\n#default,_result,,\nresult,table,_value\n_result,0,7\n'
    tables = parse_flux_csv(text)
    assert len(tables) == 1
    assert tables[0].columns[2].label == '_value'
    assert tables[0].records[0].values == {'result': '_result', 'table': 0, '_value': '7'}
