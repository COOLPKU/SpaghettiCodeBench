# Round 35: Reject unknown union tags

Reject a tag value that names none of the configured variants.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"kind": "bird", "value": {}}, Pet)
- assert e.value.message == "unknown union tag"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
