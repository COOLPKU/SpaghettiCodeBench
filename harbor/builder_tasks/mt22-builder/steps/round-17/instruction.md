# Round 17: Cron trigger field shape

`ScheduledTask` accepts `cron` as a string with exactly three whitespace separated fields (minute, hour, weekday). A cron schedule cannot also carry `interval_seconds`; violating either rule raises ValueError, non-strings raise TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- cron="*/15 9-17 *" is stored verbatim
- cron="* *" raises ValueError and cron=15 raises TypeError

Errors and side effects:
- Field contents are not parsed yet; only the three-field shape is checked.
- Supplying both cron and interval_seconds is rejected.
