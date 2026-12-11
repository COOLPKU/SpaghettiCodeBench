def test_round_26_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); b.set_task_metadata('x',queue='local'); assert b.metadata['x']=={'queue':'local'}
