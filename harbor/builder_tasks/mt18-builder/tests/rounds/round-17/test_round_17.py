def test_round_17():
    from dataclasses import dataclass
    import pytest
    from recordcraft import structure, StructureError

    @dataclass
    class Address:
        zip: int

    @dataclass
    class Customer:
        address: Address

    with pytest.raises(StructureError) as caught:
        structure({"address": {"zip": "bad"}}, Customer)
    assert caught.value.path == ("address", "zip")
    assert caught.value.message == "expected int"
