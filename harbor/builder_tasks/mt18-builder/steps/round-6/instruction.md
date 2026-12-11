# Round 6: Require exact floats

Require the exact float type for float-annotated fields so integers are rejected.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"score": 1.5}, Score) == Score(1.5)
- with pytest.raises(StructureError): structure({"score": 1}, Score)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
