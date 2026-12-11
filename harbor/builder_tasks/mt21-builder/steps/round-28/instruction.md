# Round 28: Remove an execution hook

Broker.remove_hook(phase,callback) removes the first matching registered hook from that phase; unknown phase raises KeyError, absent callback raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A removed before hook is not invoked by the next task.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
