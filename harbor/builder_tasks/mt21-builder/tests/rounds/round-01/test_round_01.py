def test_round_01_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        async def add(x,y): return x+y
        b=Broker(); b.register('add',add); h=b.enqueue('add',2,3)
        assert h.status=='queued'
        assert await b.run_one() is h
        assert h.result()==5 and h.status=='succeeded'
    asyncio.run(go())
