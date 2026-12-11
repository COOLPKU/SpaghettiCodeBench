# Round 21: Lists nested in dictionaries

Publish list targets as dictionary values so dict[str, list[int]] converts every value list with the declared element target.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure({"a": ["1"]}, dict[str, list[int]]) == {"a": [1]}

Errors and side effects:
A failing element inside the value list raises ConversionError.
