def test_round_15_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); b.register('x',lambda:1); h=b.enqueue('x'); queued=b.enqueue('x'); await b.run_one(); assert b.completed()==(h,) and queued.status=='queued'
    asyncio.run(go())
