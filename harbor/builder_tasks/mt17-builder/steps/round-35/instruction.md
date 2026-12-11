# Round 35: Unstructure mappings

unstructure converts dictionaries recursively while keeping key-value associations, so tuple values become lists.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().unstructure({"a": (1, 2)}) == {"a": [1, 2]}
- Converter().unstructure({"a": 1}) == {"a": 1}

Errors and side effects:
A plain mapping is copied rather than mutated.
