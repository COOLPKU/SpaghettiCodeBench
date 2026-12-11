def test_round_13_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    a=parse_flux_csv('#datatype,string,string,string,string\n#group,false,false,false,false\n#default,,,,\n_measurement,_field,_value,host\nm,a,1,x\nm,b,2,x\n')[0].records; p=Point.from_flux_records(a); assert p.fields=={'a':'1','b':'2'}
