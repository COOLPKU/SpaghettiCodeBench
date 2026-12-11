# Round 29: Hooks at nested depth

Publish hook application inside converted sequences: a hook registered for int transforms list[list[int]] leaves too, not only roots.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- int hook adding 5 turns [[1]] into [[6]]
- str leaves keep built-in conversion

Errors and side effects:
Each leaf invokes the hook once; conversion results are not post-processed twice.
