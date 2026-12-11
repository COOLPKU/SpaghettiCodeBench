def test_round_15():
    from dataclasses import dataclass
    from recordcraft import structure

    @dataclass
    class Address:
        zip: int

    @dataclass
    class Customer:
        address: Address

    customer = structure({"address": {"zip": 12}}, Customer)
    assert customer == Customer(Address(12))
    assert customer.address.zip == 12
