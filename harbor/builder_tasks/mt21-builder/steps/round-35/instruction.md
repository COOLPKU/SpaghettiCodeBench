# Round 35: Query registration membership

Broker.has_task(name) returns a boolean indicating exact registry membership.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- After registering x, has_task(x) is True and has_task(y) is False.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
