def test_round_16_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); b.register('y',lambda:0); b.enqueue('x'); b.enqueue('y'); assert b.call_count()==2 and b.call_count('x')==1
