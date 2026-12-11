# Round 24: Filter pending calls by name

Broker.queued_for(name) returns pending handles matching the exact task_name, in FIFO tuple order; unknown names yield an empty tuple.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- With x and y enqueued, queued_for(x) contains only x handle.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
