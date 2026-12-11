# Round 4: One-shot next run is strictly later

`next_run(task, after)` returns the anchor instant when it is strictly later than `after`, otherwise None for a consumed one-shot schedule.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- next_run before the anchor returns the anchor
- next_run exactly at the anchor returns None

Errors and side effects:
- Unsupported triggers (interval/cron) raise ValueError at this round.
- Returned datetimes are the stored anchor object, not a wall-clock reading.
