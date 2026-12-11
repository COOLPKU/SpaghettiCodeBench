# Round 31: Remove a response header

`Response.remove_header` deletes matching metadata and returns the number of physical fields removed.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- removing an existing header returns 1
- removing it again returns 0

Errors and side effects:
Absent headers are not an error.
