# Round 7: Layer precedence

File values override defaults and explicit values override file values.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- file 90 then explicit 82

Errors and side effects:
- No error; later layers win.
