# Round 15: Structure nested records

Recursively structure a field annotated with a dataclass type instead of copying the mapping.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"address": {"zip": 12}}, Customer).address == Address(12)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
