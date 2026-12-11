import asyncio
from collections import deque

__all__ = ['Closed', 'Condition', 'Event', 'Semaphore', 'Queue']

class Closed(Exception):
    """Raised by a closed primitive and delivered to waiters pending at close()."""

class Condition:
    """Notify/await gate with observable pending waiters."""

    def __init__(self):
        self._waiters = deque()
        self._closed = False

    @property
    def waiter_count(self):
        return sum((not future.done() for future in self._waiters))

    async def wait(self, timeout=None):
        if self._closed:
            raise Closed()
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

    @property
    def closed(self):
        return self._closed

    def close(self):
        if self._closed:
            return 0
        self._closed = True
        failed = 0
        for future in self._waiters:
            if not future.done():
                future.set_exception(Closed())
                failed += 1
        return failed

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
        self._closed = False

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

    @property
    def closed(self):
        return self._closed

    def close(self):
        if self._closed:
            return 0
        self._closed = True
        failed = 0
        for future in self._waiters:
            if not future.done():
                future.set_exception(Closed())
                failed += 1
        return failed

    async def wait(self, timeout=None):
        if self._closed:
            raise Closed()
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
        self._closed = False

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

    @property
    def closed(self):
        return self._closed

    def close(self):
        if self._closed:
            return 0
        self._closed = True
        failed = 0
        for future in self._waiters:
            if not future.done():
                future.set_exception(Closed())
                failed += 1
        return failed

    async def acquire(self, timeout=None):
        if self._closed:
            raise Closed()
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
    """FIFO queue with bounded capacity and non-blocking operations."""

    def __init__(self, maxsize=0):
        if not isinstance(maxsize, int) or isinstance(maxsize, bool) or maxsize < 0:
            raise ValueError('maxsize must be a nonnegative integer')
        self.maxsize = maxsize
        self._items = deque()
        self._closed = False

    @property
    def closed(self):
        return self._closed

    def close(self):
        self._closed = True
        return 0

    def qsize(self):
        return len(self._items)

    def empty(self):
        return not self._items

    def full(self):
        return self.maxsize > 0 and len(self._items) >= self.maxsize

    def put_nowait(self, item):
        if self._closed:
            raise Closed()
        if self.full():
            raise asyncio.QueueFull
        self._items.append(item)

    def get_nowait(self):
        if not self._items:
            raise Closed() if self._closed else asyncio.QueueEmpty
        return self._items.popleft()

    def peek(self):
        if not self._items:
            raise Closed() if self._closed else asyncio.QueueEmpty
        return self._items[0]

    def clear(self):
        count = len(self._items)
        self._items.clear()
        return count

    def drain(self):
        items = list(self._items)
        self._items.clear()
        return items
