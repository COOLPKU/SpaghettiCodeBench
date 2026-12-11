# Round 2: Await and release the first Condition waiter

Add async Condition.wait() and Condition.notify(). wait() suspends the calling task until notify() releases it and resolves to True. While suspended, waiter_count is one. notify() wakes that waiter, returns 1, and waiter_count returns to zero afterwards.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a suspended wait() shows waiter_count == 1
- notify() returns 1 and the suspended wait() resolves True

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
