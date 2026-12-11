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

class _Reservation:
    """One FIFO queue entry asking for `wanted` permits, holding `granted`."""

    __slots__ = ('future', 'wanted', 'granted')

    def __init__(self, future, wanted):
        self.future = future
        self.wanted = wanted
        self.granted = 0

class _PermitBatch:
    """Handle returned by acquire_many; its exit releases the whole batch."""

    def __init__(self, semaphore, count):
        self._semaphore = semaphore
        self.count = count
        self._released = False

    def release(self):
        if self._released:
            return False
        self._released = True
        self._semaphore._release_many(self.count)
        return True

    async def __aenter__(self):
        return self

    async def __aexit__(self, exc_type, exc_value, traceback):
        self.release()
        return False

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
        for reservation in self._waiters:
            if not reservation.future.done():
                reservation.future.cancel()
                cancelled += 1
        return cancelled

    @property
    def waiter_count(self):
        return sum((not reservation.future.done() for reservation in self._waiters))

    async def acquire(self, timeout=None):
        if self._value:
            self._value -= 1
            return True
        return await self._reserve(1, timeout)

    async def acquire_many(self, count, timeout=None):
        if not isinstance(count, int) or isinstance(count, bool) or count <= 0:
            raise ValueError('count must be a positive integer')
        if self._value >= count:
            self._value -= count
            return _PermitBatch(self, count)
        taken = self._value
        self._value = 0
        if not await self._reserve(count, timeout, taken):
            return False
        return _PermitBatch(self, count)

    async def _reserve(self, wanted, timeout, initial=0):
        future = asyncio.get_running_loop().create_future()
        reservation = _Reservation(future, wanted)
        reservation.granted = initial
        self._waiters.append(reservation)
        completed = False
        try:
            if timeout is None:
                await future
            elif timeout <= 0:
                return False
            else:
                await asyncio.wait_for(future, timeout)
            completed = True
            return True
        except asyncio.TimeoutError:
            return False
        finally:
            self._drop(reservation)
            if not completed and reservation.granted:
                returned = reservation.granted
                reservation.granted = 0
                self._return(returned)

    def release(self):
        for reservation in self._waiters:
            if not reservation.future.done():
                self._grant(reservation, 1)
                return
        self._value += 1

    def _release_many(self, permits):
        for _ in range(permits):
            self.release()

    def _grant(self, reservation, permits):
        reservation.granted += permits
        if reservation.granted >= reservation.wanted and not reservation.future.done():
            reservation.future.set_result(True)

    def _drop(self, reservation):
        try:
            self._waiters.remove(reservation)
        except ValueError:
            pass

    def _return(self, permits):
        remaining = permits
        while remaining:
            while self._waiters and self._waiters[0].future.done():
                self._waiters.popleft()
            if not self._waiters:
                self._value += remaining
                return
            self._grant(self._waiters[0], 1)
            remaining -= 1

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
