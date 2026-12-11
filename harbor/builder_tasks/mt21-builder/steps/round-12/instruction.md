# Round 12: Cancel pending work

Broker.cancel(handle) removes its own queued handle and sets status cancelled, returning True. For its already running or terminal handles return False. Calls never execute after queued cancellation. Handles from another broker are outside the supported domain.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Cancel one queued call; pending count becomes zero.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
