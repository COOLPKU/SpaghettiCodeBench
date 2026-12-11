def test_round_02_public_behavior():
    # Imports remain inside the test so a clean R0 package collects.
    from fluxslice import parse_flux_csv
    from pathlib import Path
    tables = parse_flux_csv((Path(__file__).resolve().parents[1]/'fixtures'/'two_tables_annotated.csv').read_text())
    assert len(tables) == 2
    assert [len(t.records) for t in tables] == [1, 1]
    assert [t.records[0].values['_value'] for t in tables] == ['7', '9']
