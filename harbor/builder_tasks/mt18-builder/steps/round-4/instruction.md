# Round 4: Require exact strings

Require the exact str type for str-annotated fields while leaving int fields as earlier.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"name": "Ada", "age": 37}, Person) == Person("Ada", 37)
- with pytest.raises(StructureError): structure({"name": 2, "age": 3}, Person)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
