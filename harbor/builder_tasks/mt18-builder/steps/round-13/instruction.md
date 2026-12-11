# Round 13: Write external aliases

Read __aliases__ (Python field name to external key) when unstructuring a record.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert unstructure(User(2)) == {"user_id": 2}

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
