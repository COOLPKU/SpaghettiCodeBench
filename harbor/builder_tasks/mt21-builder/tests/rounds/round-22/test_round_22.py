def test_round_22_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); b.register('x',lambda:0); b.enqueue('x'); await b.run_one(); assert b.run_count()==1; await b.run_one(); assert b.run_count()==1
    asyncio.run(go())
