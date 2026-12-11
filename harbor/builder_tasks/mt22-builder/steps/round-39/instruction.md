# Round 39: Weekday names in cron fields

`parse_weekday_field(text)` parses a weekday cron field accepting `mon`..`sun` (three-letter or full names, case-insensitive) and numbers 0..6, with ranges and steps and comma lists. Unknown names, out-of-range numbers and descending ranges raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- parse_weekday_field('mon-fri') == {0, 1, 2, 3, 4}
- parse_weekday_field('SAT,SUN') == {5, 6}

Errors and side effects:
- Case is ignored and full names are accepted.
- Numbers stay within 0..6; descending ranges are rejected.
