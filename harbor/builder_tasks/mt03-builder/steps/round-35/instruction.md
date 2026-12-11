# Round 35: Report Queue fullness at capacity

Queue.full() returns True when a positive maxsize has been reached and False otherwise. A queue constructed with capacity 1 is not full until one item is stored.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Queue(1).full() is False before any put
- after one put full() is True

Errors and side effects:
Queue operations preserve the stored item order and update size consistently.
