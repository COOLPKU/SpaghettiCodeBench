# Round 5: Replace a field

`set` removes every same-name physical value and inserts one value at the first former position.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- X-A a, X-B b, X-A c then set("x-a", "z") leaves [("x-a", "z"), ("X-B", "b")]

Errors and side effects:
A new name is appended; control characters in the value raise ValueError before mutation.
