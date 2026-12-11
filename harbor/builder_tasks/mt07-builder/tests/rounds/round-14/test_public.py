def test_round_14_public_behavior():
    import fluxslice
    globals().update({name: value for name, value in vars(fluxslice).items() if not name.startswith("_")})
    from pathlib import Path
    r=parse_flux_csv((Path(__file__).resolve().parents[2]/'fixtures'/'one_table_annotated.csv').read_text())[0].records[0]; q=r.select(['_value','absent'],default='NA'); assert q.values=={'_value':'7','absent':'NA'} and q.row==['7','NA']
