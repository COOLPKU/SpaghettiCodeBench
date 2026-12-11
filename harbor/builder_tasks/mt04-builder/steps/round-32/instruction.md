# Round 32: Report payload length

`content_length` reports the byte length of a payload rather than a character count.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "é".encode() has length 2
- b"" has length 0

Errors and side effects:
The helper only measures bytes-like input.
