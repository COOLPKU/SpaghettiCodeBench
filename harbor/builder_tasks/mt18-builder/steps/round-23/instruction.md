# Round 23: Pass object fields through

Allow object-annotated fields to keep any supplied value, including None, without coercion.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"value": 5}, Maybe) == Maybe(5)
- assert structure({"value": None}, Maybe) == Maybe(None)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
