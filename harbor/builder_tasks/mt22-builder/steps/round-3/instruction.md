# Round 3: One-shot due window

`is_due(task, at)` reports whether a one-shot schedule anchored at `run_at` has reached its run instant at the explicit `at`. It is False before the anchor and True at or after it. Interval and cron tasks are not yet due.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- is_due(task, 08:59) is False for an anchor of 09:00
- is_due(task, 09:00) is True

Errors and side effects:
- TypeError when `at` is not a datetime.
- The predicate never mutates the record.
