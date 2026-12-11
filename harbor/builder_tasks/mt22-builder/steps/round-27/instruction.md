# Round 27: Cron weekday restriction

`next_run` honours the weekday field (0 = Monday). It skips days whose weekday is not selected without scanning every minute of those days.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- cron "30 8 4" on a Monday returns Friday 08:30
- after Friday 08:30 the next run is the following Friday

Errors and side effects:
- Weekday 0 is Monday and 6 is Sunday.
- Days with no selected weekday are skipped.
