def test_round_40_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); b.disable('x'); b.enable('x'); assert b.enqueue('x').status=='queued'
