def test_round_21_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); b.set_context(site='local'); b.register('x',lambda:dict(b.current_context())); h=b.enqueue('x'); await b.run_one(); assert h.result()=={'task_id':h.id,'task_name':'x','site':'local'} and b.current_context()=={}
    asyncio.run(go())
