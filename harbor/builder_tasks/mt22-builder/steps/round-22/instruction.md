# Round 22: Cron field bounds enforcement

`parse_cron_field` rejects any item whose start or stop lies outside the supplied `low..high` bounds with ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- parse_cron_field("60", 0, 59) raises ValueError
- parse_cron_field("0-5", 0, 3) raises ValueError

Errors and side effects:
- The bounds check is per item and runs before values are merged.
- A step never rescues an out-of-bounds endpoint.
