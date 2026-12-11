import dataclasses


def test_unexpected_fields_keep_input_order_and_domain():
    from fieldwire import unexpected_fields

    @dataclasses.dataclass
    class Item:
        item_id: int = dataclasses.field(metadata={"encode_name": "itemId"})

    assert unexpected_fields(Item, ["itemId", "extra"]) == ("itemId", "extra")
    assert unexpected_fields(Item, ["itemId", "extra"], encoded=True) == ("extra",)
    assert unexpected_fields(Item, (key for key in ("other", "item_id", "later"))) == ("other", "later")
    assert unexpected_fields(Item(1), ()) == ()
