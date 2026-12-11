# Round 39: Require the tagged payload

Raise StructureError when a valid tag is present but the configured payload key is absent.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"kind": "cat"}, Pet)
- assert e.value.message == "missing union payload"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
