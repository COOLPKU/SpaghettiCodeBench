# Round 13: Registry summary counts

`schedule_report(registry)` returns a dict with `count`, `one_shot` and `repeating` counts for the registered tasks.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- three one-shot tasks report count=3, one_shot=3, repeating=0

Errors and side effects:
- The report is a plain dict and does not mutate the registry.
- No error path: an empty registry reports count=0.
