def test_round_03_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=parse_flux_csv('#datatype,boolean,long,double,string\n#group,false,false,false,false\n#default,,,,\nflag,n,ratio,label\nTRUE,12,1.5,ok\n'); r=t[0].records[0]; assert (r.values['flag'],r.values['n'],r.values['ratio']) == (True,12,1.5)
