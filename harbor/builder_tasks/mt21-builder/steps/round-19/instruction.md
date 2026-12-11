# Round 19: Look up registered callable

Broker.get_task(name) returns the registered callable object; unknown names raise KeyError.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- get_task returns the identical function supplied to register.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
