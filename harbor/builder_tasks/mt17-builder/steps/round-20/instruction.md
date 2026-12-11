# Round 20: Dictionaries nested in lists

Publish dict targets as list elements so list[dict[int, int]] converts each mapping independently.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure([{"1": "2"}], list[dict[int, int]]) == [{1: 2}]

Errors and side effects:
A failing mapping inside the list raises ConversionError.
