def test_round_05_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    t=parse_flux_csv((Path(__file__).resolve().parents[2]/'fixtures'/'two_tables_annotated.csv').read_text()); assert len(t)==2 and [x.records[0].table for x in t]==[0,1]
