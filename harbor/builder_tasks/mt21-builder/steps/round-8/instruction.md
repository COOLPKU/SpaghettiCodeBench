# Round 8: Query failed calls

Broker.failures() returns a tuple of failed handles in enqueue order, excluding queued and successful calls.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A task raising ValueError appears in failures after run_one.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
