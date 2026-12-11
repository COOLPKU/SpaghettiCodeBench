# Round 35: Deterministic report lines

`report_lines(registry, after)` returns one string per task sorted by task name: `name kind=<kind> next=<iso|none>`. A non-datetime `after` raises TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- lines are ordered 'a' then 'b' even though 'b' was registered first
- 'a kind=interval next=2024-05-06T09:00:00' is the first line

Errors and side effects:
- The `next` token is lowercase 'none' when the schedule is exhausted.
