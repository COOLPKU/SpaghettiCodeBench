def test_round_28_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); seen=[]; f=lambda h:seen.append(1); b.add_hook('before',f); b.remove_hook('before',f); b.register('x',lambda:0); b.enqueue('x'); await b.run_one(); assert seen==[]
    asyncio.run(go())
