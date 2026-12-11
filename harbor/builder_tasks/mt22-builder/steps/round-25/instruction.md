# Round 25: Cron due instants

`is_due` recognises cron schedules: the task is due at a whole minute whose minute, hour and weekday fields all match and that is not before the anchor. Seconds or microseconds disqualify an instant.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 09:00 matches '0 9 *' and is due
- 09:00:30 has seconds and is not due, 08:00 is before the anchor

Errors and side effects:
- Only minute-resolution instants can be due for cron tasks.
