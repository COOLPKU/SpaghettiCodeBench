def test_round_02_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); b.enqueue('x'); assert b.pending_count()==1
