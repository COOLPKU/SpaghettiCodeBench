# Round 12: Render the error path in the message

Render the stored path into the exception text as "<message> at $['key']" while keeping the plain message attribute.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({}, Sample)
- assert str(e.value) == "missing required field at $['count']"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
