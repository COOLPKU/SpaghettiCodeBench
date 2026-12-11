import dataclasses


def test_has_default_is_true_only_for_defaulted_fields():
    from fieldwire import fields

    @dataclasses.dataclass
    class Entry:
        code: int
        note: str = "n"
        tags: list = dataclasses.field(default_factory=list)

    info = {item.name: item for item in fields(Entry)}
    assert info["code"].has_default is False
    assert info["note"].has_default is True
    assert info["tags"].has_default is True
    assert {item.name: item.has_default for item in fields(Entry(1))} == {
        "code": False,
        "note": True,
        "tags": True,
    }
