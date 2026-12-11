# Round 28: Reject malformed alias metadata

Require __aliases__ to be a mapping of string field names to string external keys.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"id": 1}, BadList)
- assert e.value.message == "aliases must be a mapping"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
