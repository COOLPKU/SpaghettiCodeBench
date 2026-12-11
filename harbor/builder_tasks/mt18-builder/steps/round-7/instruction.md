# Round 7: Require a mapping input

Reject a root value that is not a mapping with StructureError instead of a raw lookup error.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure([], Sample)
- assert e.value.message == "expected mapping"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
