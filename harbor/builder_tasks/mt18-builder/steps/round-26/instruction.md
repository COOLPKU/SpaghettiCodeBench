# Round 26: Reject ambiguous aliases

Reject __aliases__ metadata in which two fields claim the same external key.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError): structure({"x": 1}, Duplicate)
- with pytest.raises(StructureError): unstructure(Duplicate(1, 2))

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
