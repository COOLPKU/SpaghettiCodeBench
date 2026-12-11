import asyncio
from collections import deque

__all__ = ['Condition', 'Event', 'Semaphore', 'Queue']

class Condition:
    """Notify/await gate with observable pending waiters."""

    def __init__(self):
        self._waiters = deque()

    @property
    def waiter_count(self):
        return sum((not future.done() for future in self._waiters))

    async def wait(self):
        future = asyncio.get_running_loop().create_future()
        self._waiters.append(future)
        try:
            await future
            return True
        finally:
            if future in self._waiters:
                self._waiters.remove(future)

    def notify(self, n=1):
        if n != 1:
            raise ValueError('only one waiter can be notified')
        for future in self._waiters:
            if not future.done():
                future.set_result(True)
                return 1
        return 0

    def notify_all(self):
        woken = 0
        for future in self._waiters:
            if not future.done():
                future.set_result(True)
                woken += 1
        return woken
