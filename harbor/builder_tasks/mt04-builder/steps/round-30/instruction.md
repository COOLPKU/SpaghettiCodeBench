# Round 30: Append a response header

`Response.add_header` appends a repeated field line instead of replacing existing values.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two add_header calls give get_all == ["a", "b"]

Errors and side effects:
Combined lookup of the appended field is "a,b".
