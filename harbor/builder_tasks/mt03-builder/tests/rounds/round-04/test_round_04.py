import asyncio


def test_condition_notify_order_is_fifo():
    from waiters import Condition

    async def run():
        condition = Condition()

        async def waiter(tag):
            await condition.wait()
            return tag

        first = asyncio.create_task(waiter("first"))
        second = asyncio.create_task(waiter("second"))
        await asyncio.sleep(0)
        assert condition.notify(1) == 1
        assert await first == "first"
        assert not second.done()
        assert condition.notify() == 1
        assert await second == "second"

    asyncio.run(run())
