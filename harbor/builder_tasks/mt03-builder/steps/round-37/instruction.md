# Round 37: Reject gets from an empty Queue

get_nowait() on an empty queue raises asyncio.QueueEmpty and returns nothing.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Queue().get_nowait() raises asyncio.QueueEmpty

Errors and side effects:
Getting from an empty queue raises asyncio.QueueEmpty.
