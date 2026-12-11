# Round 22: Accept mapping subclasses

Accept any Mapping instance as record input, not only dict.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure(MappingProxyType({"count": 1}), Sample) == Sample(1)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
