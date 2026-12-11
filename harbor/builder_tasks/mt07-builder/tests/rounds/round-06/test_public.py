def test_round_06_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=parse_flux_csv((Path(__file__).resolve().parents[2]/'fixtures'/'one_table_annotated.csv').read_text())[0].records[0]; assert t['_value']=='7' and t.values['_value']=='7' and t.row[2]=='7' and t.table==0
    import pytest
    with pytest.raises(KeyError):
        t['absent']
