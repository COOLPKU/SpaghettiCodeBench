# Round 9: Split header tokens

`tokens` splits all physical values on commas and returns trimmed lowercase tokens, skipping empty entries.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Connection: Keep-Alive, close gives ["keep-alive", "close"]
- "X-A: , one ," gives ["one"]

Errors and side effects:
Token splitting does not alter the stored fields.
