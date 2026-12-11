# Round 20: Cron field steps

`parse_cron_field` accepts a step suffix: `*/k` and `a-b/k` yield the values from the base set starting at its first value with the given stride. A non-numeric or non-positive step raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- parse_cron_field("*/20", 0, 59) == {0, 20, 40}
- parse_cron_field("10-25/5", 0, 59) == {10, 15, 20, 25}

Errors and side effects:
- A step is applied to the base start value, not the field lower bound, for ranges.
