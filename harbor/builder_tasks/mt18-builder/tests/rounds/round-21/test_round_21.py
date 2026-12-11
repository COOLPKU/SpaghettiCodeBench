def test_round_21():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Bag:
        items: list

    with pytest.raises(StructureError) as caught:
        structure({"items": []}, Bag)
    assert caught.value.message == "unsupported field type"
    assert caught.value.path == ("items",)
