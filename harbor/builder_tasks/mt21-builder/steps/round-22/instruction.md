# Round 22: Count invoked calls

Broker.run_count() counts calls removed for execution, whether successful or failed. Calling run_one on an empty queue does not increase it.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- One execution followed by an empty run_one leaves run_count at 1.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
