# Round 25: Bound pending calls by task

Broker.set_task_capacity(name,value) accepts positive int excluding bool for an existing task. Unknown task raises KeyError; invalid value raises ValueError. Enqueue rejects that task overflow with OverflowError without rejecting unrelated names. Existing pending calls are not removed.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Limit x to 1; second x enqueue fails while y still accepts a call.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
