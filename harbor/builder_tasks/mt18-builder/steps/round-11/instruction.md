# Round 11: Report the failing scalar path

Store the external key of a scalar type mismatch in the error path tuple.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"count": "x"}, Sample)
- assert e.value.path == ("count",)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
