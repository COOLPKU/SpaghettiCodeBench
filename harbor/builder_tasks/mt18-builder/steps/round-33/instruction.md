# Round 33: Inspect field annotations

Add field_types(cls): a mapping from declared field name to its annotation object.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert field_types(Person) == {"name": str, "age": int}
- assert field_types(Empty) == {}

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
