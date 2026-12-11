# Round 14: Clear queued work

Broker.clear() returns queued handles in FIFO tuple order, empties the queue, and marks those handles cancelled. Completed handles are unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A cleared queued handle becomes cancelled and cannot run.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
