import dataclasses


def test_required_reflects_literal_and_factory_defaults():
    from fieldwire import fields

    @dataclasses.dataclass
    class Entry:
        code: int
        note: str = "n"
        tags: list = dataclasses.field(default_factory=list)

    info = {item.name: item for item in fields(Entry)}
    assert info["code"].required is True
    assert info["note"].required is False
    assert info["tags"].required is False
    from_instance = {item.name: item for item in fields(Entry(1))}
    assert from_instance["code"].required is True
    assert from_instance["note"].required is False
