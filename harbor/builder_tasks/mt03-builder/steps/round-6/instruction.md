# Round 6: Ignore completed waiters in contention

waiter_count must ignore waiters whose awaitable is already finished. A waiter cancelled while pending is no longer counted, and notify() does not report waking it.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- cancelling the only waiter makes waiter_count == 0
- notify() then returns 0

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
