# Round 15: Interval next run

`next_run(task, after)` for an interval schedule returns the anchor when it is still in the future, otherwise the smallest anchor + k*interval strictly later than `after`.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- probing 09:07 with a 600s interval anchored at 09:00 returns 09:10
- probing the anchor itself returns the next slot 09:10

Errors and side effects:
- Slots stay on the anchor grid; the probe time never shifts the phase.
