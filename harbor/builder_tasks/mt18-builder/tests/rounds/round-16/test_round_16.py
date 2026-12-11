def test_round_16():
    from dataclasses import dataclass
    from recordcraft import unstructure

    @dataclass
    class Address:
        zip: int

    @dataclass
    class Customer:
        address: Address

    assert unstructure(Customer(Address(12))) == {"address": {"zip": 12}}
    assert type(unstructure(Customer(Address(1)))["address"]) is dict
