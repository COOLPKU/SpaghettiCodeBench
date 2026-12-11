# Round 6: Remove an idle registration

Broker.unregister(name) removes an existing registration, raises KeyError for missing name, and RuntimeError if calls with that exact name are queued.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Unregistering a name with pending work raises RuntimeError and preserves the call.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
