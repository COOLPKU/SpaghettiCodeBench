# Round 3: Require exact integers

Require the exact int type for int-annotated fields so booleans and floats are rejected.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"count": 4}, Sample) == Sample(4)
- with pytest.raises(StructureError): structure({"count": True}, Sample)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
