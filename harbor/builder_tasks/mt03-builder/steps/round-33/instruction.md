# Round 33: Store Queue items in FIFO order

Add Queue(maxsize=0) with put_nowait(item) and get_nowait(). Stored items are returned in insertion order.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- put 1 then 2; get_nowait() -> 1 then 2

Errors and side effects:
Queue operations preserve the stored item order and update size consistently.
