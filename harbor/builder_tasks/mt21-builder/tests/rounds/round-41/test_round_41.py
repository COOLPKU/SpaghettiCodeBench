def test_round_41_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker()
        def bad(): raise LookupError('lost')
        b.register('x',bad); h=b.enqueue('x'); await b.run_one(); assert isinstance(b.exception(h),LookupError) and str(b.exception(h))=='lost'
    asyncio.run(go())
