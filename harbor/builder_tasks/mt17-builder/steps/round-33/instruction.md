# Round 33: Unstructure sequences

Add unstructure(value): lists, tuples and sets become plain lists recursively, and scalars pass through unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter().unstructure((1, (2,))) == [1, [2]]
- Converter().unstructure({1}) == [1]
- Converter().unstructure(3) == 3

Errors and side effects:
Already-plain scalars are returned as-is; sequence inputs are not mutated.
