# Round 24: Generator iterator input

A Generator target also accepts a finite iterator: it is consumed exactly once, in order, and never re-iterated.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a generator yielding "1", "2" converts to [1, 2] and records each value once

Errors and side effects:
A non-iterable value raises ConversionError instead of leaking TypeError.
