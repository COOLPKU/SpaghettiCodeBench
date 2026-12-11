# Round 17: Prefix nested error paths

Prefix a nested field error with the containing field key so the path names the full location.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"address": {"zip": "bad"}}, Customer)
- assert e.value.path == ("address", "zip")

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
