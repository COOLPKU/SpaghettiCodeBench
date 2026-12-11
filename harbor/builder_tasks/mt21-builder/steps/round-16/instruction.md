# Round 16: Count submissions

Broker.call_count(name=None) counts all accepted enqueues, including calls that later complete or cancel. A name filters by the exact requested task_name.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- One x and one y call give total 2 and x count 1.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
