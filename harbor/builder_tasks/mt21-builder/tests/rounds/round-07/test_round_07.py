def test_round_07_behavior():
    from batchlite import Broker, Handle
    import asyncio
    async def go():
        b=Broker(); seen=[]; b.register('x',lambda:seen.append('task'))
        b.add_hook('before',lambda h:seen.append(h.status)); b.add_hook('after',lambda h:seen.append(h.status))
        b.enqueue('x'); await b.run_one(); assert seen==['running','task','succeeded']
    asyncio.run(go())
