# Round 37: List submission IDs

Broker.task_ids() returns an immutable tuple of every accepted handle id in enqueue order, retaining terminal calls. IDs are unique monotonically increasing integers local to each broker.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Two enqueues yield their two distinct ids in order.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
