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
        if not isinstance(n, int) or isinstance(n, bool) or n < 0:
            raise ValueError('n must be a nonnegative integer')
        if n == 0:
            return 0
        woken = 0
        for future in self._waiters:
            if not future.done():
                future.set_result(True)
                woken += 1
                if woken == n:
                    break
        return woken

    def notify_all(self):
        woken = 0
        for future in self._waiters:
            if not future.done():
                future.set_result(True)
                woken += 1
        return woken

    def cancel_waiters(self):
        cancelled = 0
        for future in self._waiters:
            if not future.done():
                future.cancel()
                cancelled += 1
        return cancelled

    async def wait_for(self, predicate, timeout=None):
        result = predicate()
        while not result:
            if not await self.wait(timeout):
                return result
            result = predicate()
        return result

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        return False

class Event:
    """One-shot flag whose set() releases every current waiter."""

    def __init__(self):
        self._flag = False
        self._waiters = set()

    def is_set(self):
        return self._flag

    @property
    def waiter_count(self):
        return sum((not future.done() for future in self._waiters))

    def set(self):
        self._flag = True
        for future in tuple(self._waiters):
            if not future.done():
                future.set_result(True)

    def clear(self):
        self._flag = False

    def cancel_waiters(self):
        cancelled = 0
        for future in self._waiters:
            if not future.done():
                future.cancel()
                cancelled += 1
        return cancelled

    async def wait(self, timeout=None):
        if self._flag:
            return True
        future = asyncio.get_running_loop().create_future()
        self._waiters.add(future)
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
            self._waiters.discard(future)

class Semaphore:
    """Counting semaphore with FIFO handoff and context-managed release."""

    def __init__(self, value=1):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError('value must be a nonnegative integer')
        self._value = value
        self._waiters = deque()

    @property
    def value(self):
        return self._value

    def locked(self):
        return self._value == 0

    def cancel_waiters(self):
        cancelled = 0
        for future in self._waiters:
            if not future.done():
                future.cancel()
                cancelled += 1
        return cancelled

    @property
    def waiter_count(self):
        return sum((not future.done() for future in self._waiters))

    async def acquire(self, timeout=None):
        if self._value:
            self._value -= 1
            return True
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

    def release(self):
        for future in self._waiters:
            if not future.done():
                future.set_result(True)
                return
        self._value += 1

    async def __aenter__(self):
        await self.acquire()
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        self.release()

class Queue:
    """FIFO queue with bounded capacity, non-blocking and awaitable operations."""

    def __init__(self, maxsize=0):
        if not isinstance(maxsize, int) or isinstance(maxsize, bool) or maxsize < 0:
            raise ValueError('maxsize must be a nonnegative integer')
        self.maxsize = maxsize
        self._items = deque()
        self._getters = deque()
        self._putters = deque()

    @property
    def waiter_count(self):
        return (sum((not future.done() for future in self._getters))
                + sum((not future.done() for future, _ in self._putters)))

    def qsize(self):
        return len(self._items)

    def empty(self):
        return not self._items

    def full(self):
        return self.maxsize > 0 and len(self._items) >= self.maxsize

    def put_nowait(self, item):
        if self.full():
            raise asyncio.QueueFull
        while self._getters:
            getter = self._getters.popleft()
            if not getter.done():
                getter.set_result(item)
                return
        self._items.append(item)

    def get_nowait(self):
        if not self._items:
            raise asyncio.QueueEmpty
        item = self._items.popleft()
        self._admit_putters()
        return item

    def peek(self):
        if not self._items:
            raise asyncio.QueueEmpty
        return self._items[0]

    def clear(self):
        count = len(self._items)
        self._items.clear()
        self._admit_putters()
        return count

    def drain(self):
        items = list(self._items)
        self._items.clear()
        self._admit_putters()
        return items

    def cancel_waiters(self):
        cancelled = 0
        for future in list(self._getters) + [future for future, _ in self._putters]:
            if not future.done():
                future.cancel()
                cancelled += 1
        return cancelled

    def _admit_putters(self):
        while self._putters and not self.full():
            future, item = self._putters.popleft()
            if not future.done():
                self._items.append(item)
                future.set_result(None)

    async def _finish(self, future, timeout):
        if timeout is None:
            return await future
        return await asyncio.wait_for(future, timeout)

    async def get(self, timeout=None):
        if self._items:
            return self.get_nowait()
        if timeout is not None and timeout <= 0:
            raise asyncio.TimeoutError
        future = asyncio.get_running_loop().create_future()
        self._getters.append(future)
        try:
            return await self._finish(future, timeout)
        finally:
            if future in self._getters:
                self._getters.remove(future)

    async def put(self, item, timeout=None):
        if not self.full():
            self.put_nowait(item)
            return
        if timeout is not None and timeout <= 0:
            raise asyncio.TimeoutError
        future = asyncio.get_running_loop().create_future()
        entry = (future, item)
        self._putters.append(entry)
        try:
            await self._finish(future, timeout)
        finally:
            if entry in self._putters:
                self._putters.remove(entry)
