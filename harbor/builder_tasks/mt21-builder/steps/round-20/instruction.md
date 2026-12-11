# Round 20: Configure execution context

Broker.set_context(**values) shallow-merges user context values into broker context. Values apply to subsequent calls. Reserved task_id and task_name keys are outside this bounded API. Expose a broker.context mapping for configured values.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- set_context(site=local) stores context[site] == local.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
