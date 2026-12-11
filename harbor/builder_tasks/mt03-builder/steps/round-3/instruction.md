# Round 3: Wake only the earliest pending waiter

Condition.notify() with its default count wakes only the earliest pending waiter when several are waiting, and returns 1. Later waiters stay pending and counted until further notify() calls, each of which reports how many waiters it released.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- notify() -> 1 wakes the first of two waiters
- the second waiter stays pending until another notify()

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
