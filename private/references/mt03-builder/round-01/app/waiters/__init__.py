import asyncio
from collections import deque

__all__ = ['Condition', 'Event', 'Semaphore', 'Queue']

class Condition:
    """Notify/await gate with observable pending waiters."""

    def __init__(self):
        self._waiters = deque()

    @property
    def waiter_count(self):
        return len(self._waiters)
