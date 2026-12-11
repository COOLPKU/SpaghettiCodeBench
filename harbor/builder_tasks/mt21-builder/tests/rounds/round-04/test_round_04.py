def test_round_04_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('z',lambda:0); b.register('a',lambda:0); assert b.task_names()==('a','z')
