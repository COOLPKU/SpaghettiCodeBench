# Round 9: Reject unsupported body types

Treat None as an empty body and reject other non-bytes, non-str bodies: int, list, dict and similar objects raise TypeError whose message names the type. bytes and str keep working.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response(None).body == b""
- Response(42) raises TypeError mentioning int

Errors and side effects:
No coercion of arbitrary objects through str(); the error is immediate at construction.
