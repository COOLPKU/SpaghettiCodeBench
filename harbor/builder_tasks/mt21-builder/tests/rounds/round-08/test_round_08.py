def test_round_08_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker()
        def bad(): raise ValueError('broken')
        b.register('bad',bad); h=b.enqueue('bad'); await b.run_one(); assert b.failures()==(h,) and str(h.error)=='broken'
    asyncio.run(go())
