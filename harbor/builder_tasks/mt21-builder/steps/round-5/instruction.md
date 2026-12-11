# Round 5: Broker result lookup

Broker.result(handle) returns the same result as handle.result(); incomplete work raises RuntimeError and failed work reraises its stored exception.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A completed task returning 6 is read as 6 through broker.result(handle).

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
