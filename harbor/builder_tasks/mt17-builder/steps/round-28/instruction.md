# Round 28: Dictionaries nested in dictionaries

Publish dict targets as dictionary values so dict[str, dict[int, int]] converts every nested level with its own key and value targets.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).structure({"a": {"1": "2"}}, dict[str, dict[int, int]]) == {"a": {1: 2}}
- a failing nested key raises ConversionError

Errors and side effects:
Nested key failures report the failing raw key after the outer key.
