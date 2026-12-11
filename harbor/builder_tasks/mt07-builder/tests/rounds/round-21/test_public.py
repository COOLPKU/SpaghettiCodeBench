def test_round_21_public_behavior():
    import fluxslice
    t = fluxslice.parse_flux_csv('#datatype,string,string,string,string\n#group,false,false,false,false\n#default,,,,\n_measurement,_field,_value,host\nm,a,1,x\nm,b,2,x\n')
    t2 = fluxslice.parse_flux_csv('#datatype,string,string,string,string\n#group,false,false,false,false\n#default,,,,\n_measurement,_field,_value,host\nn,c,3,y\n')
    points = fluxslice.TableList([t[0], t2[0]]).to_points()
    assert [p.to_line_protocol() for p in points] == ['m,host=x a="1"', 'm,host=x b="2"', 'n,host=y c="3"']
    assert points[0] is not points[1]
