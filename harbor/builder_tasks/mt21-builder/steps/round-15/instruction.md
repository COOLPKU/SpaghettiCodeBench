# Round 15: Query terminal executions

Broker.completed() returns succeeded and failed handles in enqueue order, excluding pending and cancelled calls.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- After running the first of two queued calls, completed contains only the first.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
