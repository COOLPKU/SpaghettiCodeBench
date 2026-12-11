# Round 26: Attach task metadata

Broker.set_task_metadata(name,**values) merges values into a per-name metadata mapping, accessible as broker.metadata[name]. Unknown names raise KeyError. Metadata does not alter task arguments.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Set queue=local on x; metadata[x] holds that value.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
