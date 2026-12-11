# Round 17: Dictionary value error path

A failing dictionary value reports the converted key as the final path part, so the path reflects the produced mapping rather than the raw input key.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- structure({'1': 'bad'}, dict[int, int]) raises ConversionError with error.path == (1,)

Errors and side effects:
The path part is the converted key, not the raw string key.
