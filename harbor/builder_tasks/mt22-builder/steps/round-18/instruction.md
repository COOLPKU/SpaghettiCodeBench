# Round 18: Cron field wildcard and single value

`parse_cron_field(text, low, high)` parses `*` into every value in the inclusive range and a bare integer into a one-element set. Other text raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- parse_cron_field("*", 0, 5) == {0, 1, 2, 3, 4, 5}
- parse_cron_field(" 3 ", 0, 59) == {3}

Errors and side effects:
- Whitespace around a single field is trimmed.
- ValueError for empty, non-numeric or multi-token input.
