# Round 38: Run instants inside a window

`due_between(registry, start, end)` returns `(datetime, task_name)` pairs for every run instant in the inclusive window, sorted by time then name. A reversed window raises ValueError and non-datetime bounds raise TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 09:00..10:00 yields three half-hour tick slots including both bounds
- 10:00..11:00 interleaves tick and once by time

Errors and side effects:
- Both window bounds are inclusive.
- A reversed window raises ValueError before any task is scanned.
