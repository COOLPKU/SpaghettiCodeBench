# Round 31: Synchronous broker scope

Support with Broker() as broker, returning the same open broker and calling shutdown on exit even when the body raises. Entering a closed broker raises RuntimeError. Pending calls are retained.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- After the with block the broker is closed.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
