# Round 2: Reject unknown input keys

Reject a mapping key that names no declared field instead of ignoring it.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError): structure({"count": 1, "extra": 2}, Sample)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
