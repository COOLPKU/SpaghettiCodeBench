# Round 40: Re-enable new submissions

Broker.enable(name) enables an existing name after disable; unknown names raise KeyError. Enabling an already enabled name is harmless.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Disable x then enable x; a new x call is accepted.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
