# Round 40: Cron records accept weekday names

`cron_fields` parses the weekday position with `parse_weekday_field`, so cron strings may use weekday names and the next-run search follows them.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- cron '0 9 mon-fri' yields weekdays {0, 1, 2, 3, 4}
- probing Friday 09:00 returns Monday 09:00

Errors and side effects:
- Numeric weekday fields keep working; the parser accepts both forms.
