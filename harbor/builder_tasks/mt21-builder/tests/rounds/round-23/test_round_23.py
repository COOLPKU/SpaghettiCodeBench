def test_round_23_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); assert b.task_status(b.enqueue('x'))=='queued'
