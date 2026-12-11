# Round 38: Unhashable set elements

A set target whose converted element is unhashable raises ConversionError naming the set position instead of leaking TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- structure([[1]], set[list[int]]) raises ConversionError
- the error message mentions 'unhashable'

Errors and side effects:
The type error from building the set is wrapped with the set path.
