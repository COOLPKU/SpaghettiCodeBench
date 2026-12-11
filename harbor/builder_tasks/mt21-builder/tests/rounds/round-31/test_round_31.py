def test_round_31_behavior():
    from batchlite import Broker, Handle
    import asyncio
    with Broker() as b: assert not b.is_closed()
    assert b.is_closed()
