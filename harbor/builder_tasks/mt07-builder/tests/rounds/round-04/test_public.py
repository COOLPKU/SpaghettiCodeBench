def test_round_04_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=parse_flux_csv('#datatype,string,long\n#group,true,false\n#default,host,0\nhost,_value\na,\n'); c=t[0].columns; r=t[0].records[0]; assert [(x.index,x.label,x.group,x.default) for x in c] == [(0,'host',True,'host'),(1,'_value',False,'0')]; assert r.row == ['a','0']
