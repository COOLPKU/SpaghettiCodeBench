def test_round_17_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(2); b.register('x',lambda:0); b.enqueue('x'); assert b.available_capacity()==1
