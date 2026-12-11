# Round 1: Parse one header field

Headers stores one `Name: value` field; lookup trims optional whitespace and matches the name case-insensitively.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- X-A: one gives get("x-a") == "one"
- absent names return None

Errors and side effects:
A colon-less input is stored as a name with an empty value at this stage; no validation yet.
