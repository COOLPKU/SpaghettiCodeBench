def test_round_03_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); seen=[]
        b.register('x',lambda v:seen.append(v))
        a=b.enqueue('x',1); z=b.enqueue('x',2)
        assert await b.drain()==[a,z] and seen==[1,2] and not b.pending
    asyncio.run(go())
