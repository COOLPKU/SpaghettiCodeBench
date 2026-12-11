def test_round_33_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); seen=[]; b.register('x',lambda:seen.append(1)); h=b.enqueue('x'); assert await b.close_and_drain()==[h] and seen==[1] and b.is_closed()
    asyncio.run(go())
