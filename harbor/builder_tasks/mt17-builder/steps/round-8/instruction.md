# Round 8: Hook failure wrapping

A hook exception must not escape as its original type: structure converts it into ConversionError whose cause is the original exception, while a hook that succeeds still returns its result.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- an int hook raising ZeroDivisionError makes structure(1, int) raise ConversionError
- the ConversionError cause is the ZeroDivisionError

Errors and side effects:
The original exception is chained, never replaced silently.
