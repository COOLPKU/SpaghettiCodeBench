# Round 27: Return detached metadata

Broker.task_metadata(name) returns a shallow dict copy of its metadata (empty if none). Editing the returned dictionary must not change stored metadata.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Modify a returned metadata dict; a fresh lookup retains the original value.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
