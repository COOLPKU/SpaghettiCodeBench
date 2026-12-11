# Round 36: Clear hooks for a phase

Broker.clear_hooks(phase) removes every callback for the before or after phase; unknown phase raises KeyError. It does not affect the other phase.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Clearing before hooks stops all before callbacks on subsequent runs.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
