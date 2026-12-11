# Round 4: Accept an explicit one-waiter count

Condition.notify(1) accepts an explicit count and releases the earliest pending waiter, returning one while later waiters remain pending.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- notify(1) wakes the first waiter and returns 1
- a later pending waiter stays blocked

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
