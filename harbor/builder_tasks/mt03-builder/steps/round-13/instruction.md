# Round 13: Group notification in a Condition context manager

Condition supports async context management: `async with condition as entered` yields the same condition object and normal exits do not alter pending waiters or counts. The context manager is a grouping/spelling aid for notify() blocks, not a mutual-exclusion gate.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- async with condition as entered: entered is condition
- notify() inside the block still wakes an outside pending waiter

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
