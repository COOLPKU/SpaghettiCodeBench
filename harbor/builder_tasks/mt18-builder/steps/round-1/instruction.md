# Round 1: Expose record conversion and its error type

Add structure(mapping, cls) and unstructure(instance) for a dataclass with one required integer field, plus StructureError(ValueError) carrying message and path attributes.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"count": 4}, Sample) == Sample(4)
- assert unstructure(Sample(4)) == {"count": 4}

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
