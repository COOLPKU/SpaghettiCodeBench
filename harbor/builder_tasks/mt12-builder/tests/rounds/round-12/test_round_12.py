import dataclasses


def test_missing_required_reports_declaration_order():
    from fieldwire import missing_required

    @dataclasses.dataclass
    class Entry:
        item_id: int = dataclasses.field(metadata={"encode_name": "itemId"})
        count: int = 0
        note: str = dataclasses.field(default="n")

    assert missing_required(Entry, []) == ("item_id",)
    assert missing_required(Entry, ["item_id"]) == ()
    assert missing_required(Entry, (key for key in ("itemId",)), encoded=True) == ()
    assert missing_required(Entry, (key for key in ("status",)), encoded=True) == ("item_id",)

    @dataclasses.dataclass
    class Pair:
        first: int
        second: int
        optional: int = 5

    assert missing_required(Pair, ["second"]) == ("first",)
    assert missing_required(Pair(1, 2), ["second"]) == ("first",)
