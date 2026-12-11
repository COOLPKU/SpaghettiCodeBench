# Round 8: Require a dataclass target

Reject a target type that is not a dataclass class with StructureError instead of attempting construction.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"x": 1}, int)
- assert e.value.message == "target must be a dataclass"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
