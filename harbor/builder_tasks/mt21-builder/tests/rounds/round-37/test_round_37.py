def test_round_37_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); a=b.enqueue('x'); z=b.enqueue('x'); assert b.task_ids()==(a.id,z.id) and a.id!=z.id
