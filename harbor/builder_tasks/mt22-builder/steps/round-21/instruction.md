# Round 21: Cron field comma lists

`parse_cron_field` splits a comma separated list and unions the parsed items, so wildcards, ranges and steps may be combined. An empty list item raises ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- parse_cron_field("5,10-12", 0, 59) == {5, 10, 11, 12}
- parse_cron_field("0,30,*/20", 0, 59) == {0, 20, 30, 40}

Errors and side effects:
- Duplicates collapse into one set.
- Empty list items are an error, not ignored.
