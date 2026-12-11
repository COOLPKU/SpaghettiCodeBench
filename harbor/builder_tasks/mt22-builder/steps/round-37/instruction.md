# Round 37: Payload copies

`task.with_payload(args, kwargs)` returns a new record with copied positional and keyword payloads while preserving name, anchor, trigger and labels. The source record keeps its own payload.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with_payload([2, 3], {'y': 2}) stores args (2, 3) and kwargs {'y': 2}
- the original record still has args (1,) and kwargs {'x': 1}

Errors and side effects:
- Stored payloads are copies, so later caller mutation is inert.
- TypeError for non-iterable args or a non-dict kwargs, matching construction rules.
