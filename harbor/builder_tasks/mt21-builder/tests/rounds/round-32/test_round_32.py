def test_round_32_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        async with Broker() as b: assert not b.is_closed()
        assert b.is_closed()
    asyncio.run(go())
