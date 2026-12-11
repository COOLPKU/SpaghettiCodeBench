def test_round_14_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); h=b.enqueue('x'); assert b.clear()==(h,) and h.status=='cancelled' and not b.pending
