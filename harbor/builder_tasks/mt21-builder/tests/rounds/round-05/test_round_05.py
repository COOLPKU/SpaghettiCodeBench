def test_round_05_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); b.register('x',lambda:6); h=b.enqueue('x'); await b.run_one(); assert b.result(h)==6
    asyncio.run(go())
