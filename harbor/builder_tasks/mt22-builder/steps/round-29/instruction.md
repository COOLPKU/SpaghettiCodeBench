# Round 29: Upcoming run instants

`upcoming(task, after, count)` returns the next `count` run instants strictly after `after`, stopping early when the schedule is exhausted. A non-positive or non-integer count raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- cron "0 */6 *" from 07:00 yields 12:00, 18:00, then 00:00 next day
- an exhausted one-shot yields an empty list

Errors and side effects:
- Results are strictly increasing.
- Invalid counts fail before any calculation.
