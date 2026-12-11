def test_round_13_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); b.register('x',lambda:9); b.register_alias('y','x'); h=b.enqueue('y'); await b.run_one(); assert h.task_name=='y' and h.result()==9
    asyncio.run(go())
