# Round 18: List index error path

A failing list element reports its index as the final path part, and elements after the failure are not converted.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- structure(['1', 'bad'], list[int]) raises ConversionError with error.path == (1,)

Errors and side effects:
The path part is the zero-based position of the failing element.
