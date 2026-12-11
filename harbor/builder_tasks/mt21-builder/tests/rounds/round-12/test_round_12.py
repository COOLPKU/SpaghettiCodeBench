def test_round_12_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); h=b.enqueue('x'); assert b.cancel(h) and not b.pending
