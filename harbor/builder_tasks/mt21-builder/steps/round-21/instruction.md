# Round 21: Read task-local context

Broker.current_context() returns the current task execution mapping, containing task_id, task_name and configured context. The context is active through before/task/after hooks and reset after run_one, including errors. Outside a broker run it is empty.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A task reads its id/name/site; after run_one the caller reads an empty mapping.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
