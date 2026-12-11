def test_round_27_behavior():
    from batchlite import Broker, Handle
    import asyncio
    b=Broker(); b.register('x',lambda:0); b.set_task_metadata('x',queue='local'); copy=b.task_metadata('x'); copy['queue']='other'; assert b.task_metadata('x')=={'queue':'local'}
