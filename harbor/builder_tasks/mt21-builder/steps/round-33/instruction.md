# Round 33: Graceful draining close

await Broker.close_and_drain() closes new submissions first, then drains every pending call and returns completed handles in FIFO order. Unlike aclose(), it executes pending calls rather than cancelling them.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- One pending call executes during close_and_drain and the broker remains closed.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
