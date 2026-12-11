# Round 39: Disable new submissions

Broker.disable(name) disallows future enqueues for an existing name with RuntimeError, without discarding already queued calls. Unknown names raise KeyError. Aliases have independent enabled state.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- After disabling x, enqueue(x) raises RuntimeError.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
