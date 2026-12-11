# Round 2: Reject malformed header lines

Header input rejects lines without a colon, embedded CR or LF, empty names, and C0 control bytes in values.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "broken" raises ValueError
- "X-A: a\x00b" raises ValueError
- "X-A: a\r\nB: c" raises ValueError

Errors and side effects:
Rejection happens before any field is recorded; a later valid line still parses.
