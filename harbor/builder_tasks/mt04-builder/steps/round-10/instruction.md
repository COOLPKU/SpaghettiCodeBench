# Round 10: Report field containment

Membership tests whether a name has at least one physical value, case-insensitively.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "x-a" in Headers(["X-A: "]) is true
- "x-b" not in Headers(["X-A: v"])

Errors and side effects:
Containment ignores the value content, including an empty value.
