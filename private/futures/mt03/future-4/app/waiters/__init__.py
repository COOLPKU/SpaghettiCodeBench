import asyncio
from collections import deque

__all__ = ['Condition', 'Event', 'Semaphore', 'Queue']

def _check_priority(priority):
    if not isinstance(priority, int) or isinstance(priority, bool):
        raise ValueError('priority must be an integer')

def _enqueue(waiters, priorities, future, priority):
    priorities[future] = priority
    index = len(waiters)
    while index and priorities[waiters[index - 1]] < priority:
        index -= 1
    waiters.insert(index, future)

def _dequeue(waiters, priorities, future):
    if future in waiters:
        waiters.remove(future)
    priorities.pop(future, None)

class Condition:
    """Notify/await gate with observable pending waiters."""

    def __init__(self):
        self._waiters = deque()
        self._priorities = {}

    @property
    def waiter_count(self):
        return sum((not future.done() for future in self._waiters))

    async def wait(self, timeout=None, priority=0):
        _check_priority(priority)
        future = asyncio.get_running_loop().create_future()
        _enqueue(self._waiters, self._priorities, future, priority)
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
            _dequeue(self._waiters, self._priorities, future)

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

    async def wait_for(self, predicate, timeout=None, priority=0):
        _check_priority(priority)
        result = predicate()
        while not result:
            if not await self.wait(timeout, priority=priority):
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
        self._waiters = deque()
        self._priorities = {}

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

    async def wait(self, timeout=None, priority=0):
        _check_priority(priority)
        if self._flag:
            return True
        future = asyncio.get_running_loop().create_future()
        _enqueue(self._waiters, self._priorities, future, priority)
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
            _dequeue(self._waiters, self._priorities, future)

class Semaphore:
    """Counting semaphore with FIFO handoff and context-managed release."""

    def __init__(self, value=1):
        if not isinstance(value, int) or isinstance(value, bool) or value < 0:
            raise ValueError('value must be a nonnegative integer')
        self._value = value
        self._waiters = deque()
        self._priorities = {}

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

    async def acquire(self, timeout=None, priority=0):
        _check_priority(priority)
        if self._value:
            self._value -= 1
            return True
        future = asyncio.get_running_loop().create_future()
        _enqueue(self._waiters, self._priorities, future, priority)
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
            _dequeue(self._waiters, self._priorities, future)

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

    def qsize(self):
        return len(self._items)

    def empty(self):
        return not self._items

    def full(self):
        return self.maxsize > 0 and len(self._items) >= self.maxsize

    def put_nowait(self, item):
        if self.full():
            raise asyncio.QueueFull
        self._items.append(item)

    def get_nowait(self):
        if not self._items:
            raise asyncio.QueueEmpty
        return self._items.popleft()

    def peek(self):
        if not self._items:
            raise asyncio.QueueEmpty
        return self._items[0]

    def clear(self):
        count = len(self._items)
        self._items.clear()
        return count

    def drain(self):
        items = list(self._items)
        self._items.clear()
        return items
