# Round 19: Lists nested in lists

Publish list targets as list elements so list[list[int]] converts inner lists element-wise.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure([["1"]], list[list[int]]) == [[1]]
- Converter().structure([["1"]], list[list[int]]) raises ConversionError

Errors and side effects:
Strictness still applies at the innermost leaf.
