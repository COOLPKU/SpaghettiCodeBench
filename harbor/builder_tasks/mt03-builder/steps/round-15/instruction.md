# Round 15: Recheck wait_for after notification

While the predicate remains falsy, wait_for() awaits a notification, re-evaluates the predicate, and returns the first truthy result. A predicate that becomes true before notify() is observed after the notification is delivered.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- false predicate blocks, notify() delivers, wait_for returns True
- no waiter remains after completion

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
