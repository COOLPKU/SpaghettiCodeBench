# Round 17: Inspect remaining queue capacity

Broker.available_capacity() returns None for unbounded brokers, otherwise capacity minus current pending count. Running and completed calls do not consume queue slots.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Capacity 2 with one queued call gives available_capacity() == 1.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
