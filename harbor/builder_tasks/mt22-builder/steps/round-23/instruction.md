# Round 23: Interval due instants

`is_due` now recognises interval schedules: the task is due exactly at anchor + k*interval and never before the anchor or between slots.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 09:15 is due for a 900s interval anchored at 09:00
- 09:05 is not due

Errors and side effects:
- The elapsed check is derived from the explicit probe instant.
