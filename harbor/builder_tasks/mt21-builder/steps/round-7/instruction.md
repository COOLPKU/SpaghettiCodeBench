# Round 7: Ordered execution hooks

Broker.add_hook(phase,callback) appends a callable to phase before or after. Callbacks receive the handle and may be sync or async. Before runs while status is running; after runs with final status. Unknown phases raise ValueError; noncallables raise TypeError. Before hook errors are stored as task failures; after hook errors propagate from run_one.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Before hook, task, after hook append running, task, succeeded in order.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
