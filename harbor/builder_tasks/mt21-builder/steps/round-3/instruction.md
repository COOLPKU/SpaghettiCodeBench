# Round 3: Drain the FIFO queue

await Broker.drain() repeatedly awaits run_one() until no queued work remains; return handles in execution order. Task errors are stored and do not stop draining.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Enqueue values 1 and 2; drain returns their two handles and invokes them in that order.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
