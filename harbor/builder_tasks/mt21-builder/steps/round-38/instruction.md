# Round 38: Inspect detached call arguments

Broker.task_arguments(handle) returns (args_tuple, kwargs_copy). Keyword-dict mutations to that returned copy do not affect execution arguments. Nested argument values are not deep-copied.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A handle for positional 2 and a=3 yields ((2,), {a:3}).

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
