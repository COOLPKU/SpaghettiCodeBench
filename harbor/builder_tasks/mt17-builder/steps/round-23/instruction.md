# Round 23: Generator target

Publish Generator[T, None, None]: a finite sequence input converts to an iterable of converted items in order.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- list(Converter(strict=False).structure(["1"], Generator[int, None, None])) == [1]
- Converter().structure('1', Generator[int, None, None]) raises ConversionError

Errors and side effects:
Non-sequence input raises ConversionError; element failures raise ConversionError.
