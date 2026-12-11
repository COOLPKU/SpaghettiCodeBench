def test_round_07_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=parse_flux_csv('#datatype,string,string,string,string\n#group,false,false,false,false\n#default,,,,\n_measurement,_field,_value,host\nm,v,7,a\n')[0]; p=Point.from_flux_record(t.records[0]); assert p.measurement=='m' and p.fields['v']=='7' and p.tags=={'host':'a'}
