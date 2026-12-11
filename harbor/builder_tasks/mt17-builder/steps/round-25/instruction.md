# Round 25: Lazy generator conversion

A Generator target defers element conversion until iteration: creating the result never converts, and a failing element raises ConversionError only when the result is consumed.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- structure(['1', 'bad'], Generator[int, None, None]) returns before any element is converted
- consuming that result raises ConversionError
- consuming a valid input yields [1, 2]

Errors and side effects:
No error at call time; the element failure surfaces during iteration.
