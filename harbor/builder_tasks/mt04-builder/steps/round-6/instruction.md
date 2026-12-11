# Round 6: Append a field

`add` appends one more physical value without disturbing existing ones.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- add("x-a", "b") after X-A: a gives get_all == ["a", "b"]

Errors and side effects:
Invalid names or values raise ValueError and leave the collection unchanged.
