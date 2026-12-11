import dataclasses


def test_defaulted_fields_never_invokes_factories():
    from fieldwire import defaulted_fields

    calls = []

    def factory():
        calls.append(1)
        return []

    @dataclasses.dataclass
    class Item:
        id: int
        code: str = "N"
        events: list = dataclasses.field(default_factory=factory)

    assert defaulted_fields(Item, ["id"]) == ("code", "events")
    assert calls == []

    @dataclasses.dataclass
    class Aliased:
        id: int
        display_name: str = dataclasses.field(default="n", metadata={"encode_name": "displayName"})
        count: int = 0

    assert defaulted_fields(Aliased, ["displayName"], encoded=True) == ("count",)
    assert defaulted_fields(Aliased, ["display_name"]) == ("count",)
