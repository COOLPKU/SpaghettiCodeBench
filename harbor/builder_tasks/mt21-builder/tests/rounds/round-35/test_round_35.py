def test_round_35_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); assert b.has_task('x') and not b.has_task('y')
