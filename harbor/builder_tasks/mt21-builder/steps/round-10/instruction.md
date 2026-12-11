# Round 10: Reject new work after shutdown

Broker.shutdown() synchronously marks the broker closed. New register and enqueue calls raise RuntimeError. Existing queued calls remain explicitly runnable. Shutdown is idempotent.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- enqueue after shutdown raises RuntimeError without creating a handle.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
