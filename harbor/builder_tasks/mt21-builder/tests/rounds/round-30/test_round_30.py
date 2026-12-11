def test_round_30_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); b.register('x',lambda n:n); first=b.enqueue('x',1); target=b.enqueue('x',2); tail=b.enqueue('x',3); assert await b.run_until(target) is target and first.result()==1 and target.result()==2 and tail.status=='queued'
    asyncio.run(go())
