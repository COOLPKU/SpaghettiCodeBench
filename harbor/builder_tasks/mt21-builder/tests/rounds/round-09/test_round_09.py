def test_round_09_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); h=b.enqueue('x'); snap=b.queued(); b.enqueue('x'); assert snap==(h,)
