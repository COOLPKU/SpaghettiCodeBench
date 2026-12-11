# Round 34: Unstructure iterators

unstructure also accepts a finite iterator and returns the plain list of its unstructured items.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().unstructure(iter([1, 2])) == [1, 2]
- nested itertools.repeat-free generators are consumed once

Errors and side effects:
Returning the iterator itself is not acceptable; a list is produced.
