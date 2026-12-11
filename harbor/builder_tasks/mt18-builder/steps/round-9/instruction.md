# Round 9: Report missing fields

Raise StructureError with the stable message "missing required field" when a required key is absent.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({}, Sample)
- assert e.value.message == "missing required field"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
