def test_validate_local_refs_reports_dangling_and_external():
    from fieldwire import validate_local_refs

    schema = {
        "properties": {"value": {"$ref": "#/$defs/Ok"}},
        "$defs": {
            "Ok": {"type": "string"},
            "Bad": {"$ref": "#/$defs/Missing"},
        },
        "remote": {"$ref": "https://example.org/schema"},
        "root": {"$ref": "#"},
    }
    assert validate_local_refs(schema) == (
        "#/$defs/Missing",
        "https://example.org/schema",
    )
    assert validate_local_refs({}) == ()
