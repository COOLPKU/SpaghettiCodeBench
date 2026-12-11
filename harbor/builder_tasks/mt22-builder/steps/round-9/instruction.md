# Round 9: Due tasks in deterministic order

`registry.due(at)` returns the tasks due at `at` ordered by anchor time and then by task name, using the published due predicate.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two tasks anchored at 08:00 and one at 10:00; probing 09:00 yields ['a', 'b']
- the 10:00 task is excluded

Errors and side effects:
- The probe instant is explicit; no clock read occurs.
- TypeError when `at` is not a datetime; the registry is unchanged.
