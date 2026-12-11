# Round 5: Release every waiter with notify_all

Add Condition.notify_all() that wakes every pending waiter and returns how many it woke. All suspended wait() calls resolve to True and waiter_count becomes zero.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- three pending waiters: notify_all() == 3
- after gather, waiter_count == 0

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
