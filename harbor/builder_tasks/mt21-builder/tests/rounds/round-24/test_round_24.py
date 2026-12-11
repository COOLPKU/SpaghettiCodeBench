def test_round_24_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); b.register('y',lambda:0); h=b.enqueue('x'); b.enqueue('y'); assert b.queued_for('x')==(h,)
