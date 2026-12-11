# Round 13: Register task aliases

Broker.register_alias(alias,target) registers the target callable under another name, returning alias. Missing target raises KeyError; existing alias is a duplicate registration error. Enqueued aliases retain the alias task_name.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Alias y of x runs x callable and produces result 9 under name y.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
