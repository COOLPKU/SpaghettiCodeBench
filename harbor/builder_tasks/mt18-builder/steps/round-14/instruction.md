# Round 14: Read external aliases

Read __aliases__ when structuring so the external key feeds the Python field.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"user_id": 8}, User) == User(8)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
