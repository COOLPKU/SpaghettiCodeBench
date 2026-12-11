def test_round_11_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); assert not b.is_closed(); b.shutdown(); assert b.is_closed()
