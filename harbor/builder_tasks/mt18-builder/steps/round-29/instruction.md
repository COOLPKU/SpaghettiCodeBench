# Round 29: Report the first unknown key path

Store the alphabetically first unknown input key in the unknown-field error path.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"count": 1, "z": 2, "a": 3}, Sample)
- assert e.value.path == ("a",)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
