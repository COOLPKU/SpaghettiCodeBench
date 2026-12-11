def test_round_19_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); f=lambda:1; b.register('x',f); assert b.get_task('x') is f
