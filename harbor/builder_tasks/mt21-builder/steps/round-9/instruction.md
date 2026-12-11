# Round 9: Snapshot pending calls

Broker.queued() returns a tuple of current queued handles in FIFO order; future enqueues do not change an existing tuple.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A one-handle snapshot stays length one after another enqueue.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
