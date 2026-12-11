# Round 30: Inspect declared field names

Add field_names(cls): the declared field names in declaration order, including init=False fields.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert field_names(Pair) == ("left", "right")
- assert field_names(Empty) == ()

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
