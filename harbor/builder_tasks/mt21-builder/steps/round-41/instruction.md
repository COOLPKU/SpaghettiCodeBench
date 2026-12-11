# Round 41: Inspect original task error

Broker.exception(handle) returns the original captured exception instance for failed work, or None for a handle without a captured error. It does not reraise or consume the error.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A task raising LookupError(lost) produces that same stored error via exception(handle).

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
