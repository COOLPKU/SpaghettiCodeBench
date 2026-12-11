# Round 16: Probe instants must be datetimes

`next_run` raises TypeError when `after` is not a `datetime`, for every trigger kind.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- next_run(task, '2024-05-06T08:00:00') raises TypeError
- next_run(task, 0) raises TypeError

Errors and side effects:
- The check happens before trigger dispatch, so no partial calculation occurs.
