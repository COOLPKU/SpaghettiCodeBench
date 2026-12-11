# Round 21: Reject unsupported annotations

Reject a field whose annotation is outside int, str, bool, float, object, and declared dataclass records.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"items": []}, Bag)
- assert e.value.message == "unsupported field type"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
