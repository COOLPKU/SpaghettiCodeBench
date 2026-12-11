# Round 30: Execute through a target

await Broker.run_until(handle) explicitly executes FIFO queued calls until its own target handle is no longer queued, then returns it. Calls after the target stay queued. Passing terminal handles performs no work. Foreign or concurrently running handles are out of scope.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Queue first, target, tail; run_until(target) leaves tail queued.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
