# Round 19: Cron field ranges

`parse_cron_field` also accepts `a-b` ranges, returning every value from a to b inclusive. Reversed or malformed ranges raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- parse_cron_field("2-4", 0, 59) == {2, 3, 4}
- parse_cron_field("4-2", 0, 59) raises ValueError

Errors and side effects:
- Ranges are inclusive at both ends.
- Non-numeric or reversed ranges are rejected.
