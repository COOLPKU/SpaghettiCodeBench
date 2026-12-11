# Round 27: Fixed tuples nested in lists

Publish fixed tuple targets as list elements so per-position targets and arity checks apply at that depth.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure([[1, 'x']], list[tuple[int, str]]) == [(1, 'x')]
- a nested tuple of the wrong length raises ConversionError

Errors and side effects:
Nested arity mismatch raises ConversionError at the enclosing list index.
