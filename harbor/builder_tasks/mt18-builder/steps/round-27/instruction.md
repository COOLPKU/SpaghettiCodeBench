# Round 27: Reject aliases of unknown fields

Reject alias metadata whose Python field name is not declared on the dataclass.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"count": 1}, Weird)
- assert e.value.message.startswith("alias names unknown field")

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
