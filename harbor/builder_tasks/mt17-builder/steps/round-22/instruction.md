# Round 22: Carried caller path in nested failures

A caller-supplied path prefix is carried into nested conversions: structure(value, target, path=("root",)) reports that prefix first, followed by every enclosing index and key down to the failing leaf.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- structure([{'a': ['bad']}], list[dict[str, list[int]]], path=('root',)) raises ConversionError with error.path == ('root', 0, 'a', 0)

Errors and side effects:
The caller prefix stays first; container parts follow in encounter order.
