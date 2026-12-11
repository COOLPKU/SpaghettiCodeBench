# Round 26: Cron next run for minute and hour fields

`next_run` computes the first whole minute strictly after `after` whose minute and hour match the cron fields, searching at most 366 days ahead and returning None when the horizon is exhausted. Weekday-restricted fields are not supported yet and yield None.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- cron "15 9 *" probed at 08:00 returns 09:15 the same day
- probing exactly at 09:15 moves to the next day

Errors and side effects:
- Search starts at the next whole minute, so the probe's seconds are ignored.
- Weekday-restricted cron fields still return None at this round.
