# Round 5: Require exact booleans

Require the exact bool type for bool-annotated fields so integers are rejected.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"active": False}, Flag) == Flag(False)
- with pytest.raises(StructureError): structure({"active": 0}, Flag)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
