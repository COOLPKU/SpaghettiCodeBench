# Round 27: Update the response status

`set_status` validates and stores a new status code.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- set_status(304) makes status 304
- set_status(99) raises ValueError

Errors and side effects:
A rejected status leaves the previous code in place.
