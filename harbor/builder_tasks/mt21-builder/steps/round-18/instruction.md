# Round 18: Change queue capacity

Broker.configure_capacity(value) accepts None or a positive int excluding bool. Reject invalid values and values below pending count with ValueError without mutation. It does not discard calls.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A capacity-one broker can be increased to capacity two.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
