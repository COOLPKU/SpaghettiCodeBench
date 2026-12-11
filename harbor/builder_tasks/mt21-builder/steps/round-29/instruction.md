# Round 29: Find a submitted handle

Broker.handle(task_id) returns the identical accepted handle, including terminal handles. Unknown IDs raise StopIteration.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Looking up an enqueued id returns that same handle object.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
