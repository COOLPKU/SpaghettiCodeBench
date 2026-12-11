# Round 37: Roundtrip nested mapping

Publish roundtrip for nested dictionary annotations, returning plain dictionaries of plain lists with every leaf converted.

Preserve all earlier published behavior. Implement this in the product namespace `convertlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Converter(strict=False).roundtrip({"a": ["2"]}, dict[str, list[int]]) == {"a": [2]}
- Converted tuple leaves inside roundtrip results appear as lists

Errors and side effects:
Nested structure failures raise ConversionError before unstructure.
