# Round 34: Report Queue size and emptiness

Queue.qsize() returns the stored item count and empty() reports whether nothing is stored. Both reflect put_nowait() immediately.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- new queue: empty() True, qsize() 0
- after one put: empty() False, qsize() 1

Errors and side effects:
Queue operations preserve the stored item order and update size consistently.
