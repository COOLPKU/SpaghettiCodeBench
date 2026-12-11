# Round 32: Asynchronous broker scope

Support async with Broker() as broker, returning the same open broker. On exit cancel all queued handles and close the broker, including exceptional exits. Entering a closed broker raises RuntimeError.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- After async with the broker is closed and no queued calls remain.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
