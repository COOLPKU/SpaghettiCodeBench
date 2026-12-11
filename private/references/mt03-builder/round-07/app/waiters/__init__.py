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

    async def wait(self, timeout=None):
        future = asyncio.get_running_loop().create_future()
        self._waiters.append(future)
        try:
            if timeout is None:
                await future
            elif timeout <= 0:
                return False
            else:
                await asyncio.wait_for(future, timeout)
            return True
        except asyncio.TimeoutError:
            return False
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
