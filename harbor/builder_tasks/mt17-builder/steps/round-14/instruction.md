# Round 14: Fixed heterogeneous tuple target

Publish fixed tuple annotations such as tuple[int, str]: each position uses its own target and a length mismatch raises ConversionError before any element is converted.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().structure([1, 'x'], tuple[int, str]) == (1, 'x')
- Converter().structure([1], tuple[int, str]) raises ConversionError

Errors and side effects:
Arity mismatch raises ConversionError; element hooks are not invoked for a rejected shape.
