def test_round_18_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(1); b.configure_capacity(2); assert b.capacity==2
