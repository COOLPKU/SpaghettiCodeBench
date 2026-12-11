# Round 38: Peek at the next Queue item

Add Queue.peek() -> item, which returns the oldest stored item without removing it. Calling peek() on an empty queue raises asyncio.QueueEmpty.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- after adding two items peek() returns the first
- the first item remains available to get_nowait() and empty Queue.peek() raises QueueEmpty

Errors and side effects:
Peeking at an empty queue raises asyncio.QueueEmpty without changing queue state.
