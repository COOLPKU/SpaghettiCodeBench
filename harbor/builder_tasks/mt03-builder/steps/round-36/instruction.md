# Round 36: Reject puts into a full Queue

put_nowait() on a full queue raises asyncio.QueueFull and stores nothing, leaving qsize() unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Queue(1) with one item: put_nowait(2) raises asyncio.QueueFull
- qsize() stays 1

Errors and side effects:
Putting into a full queue raises asyncio.QueueFull without storing the item.
