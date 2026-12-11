def test_round_29_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); h=b.enqueue('x'); assert b.handle(h.id) is h
