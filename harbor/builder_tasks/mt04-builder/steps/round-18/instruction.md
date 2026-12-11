# Round 18: Parse Vary field names

`parse_vary` splits a Vary value into ordered names and drops case-insensitive repeats, keeping the first spelling.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "Accept, accept, Origin" gives ["Accept", "Origin"]

Errors and side effects:
No sorting or case normalization of the returned names.
