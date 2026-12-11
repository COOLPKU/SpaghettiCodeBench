# Round 41: Drain items from a Queue

Add Queue.drain() -> list, returning all stored items in FIFO order and emptying the queue. A second drain on the now-empty queue returns an empty list.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- items are returned in insertion order
- the queue is empty afterwards and a second drain returns []

Errors and side effects:
drain preserves FIFO order and empties the queue.
