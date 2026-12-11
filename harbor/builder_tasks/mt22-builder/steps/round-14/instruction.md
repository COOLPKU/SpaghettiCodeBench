# Round 14: Interval trigger validation

`ScheduledTask` accepts `interval_seconds` only as a positive integer. Bools and non-integers raise TypeError; zero and negative values raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- interval_seconds=300 is stored
- interval_seconds=0 raises ValueError; interval_seconds=True raises TypeError

Errors and side effects:
- Validation runs before the record is usable, so no invalid interval is stored.
