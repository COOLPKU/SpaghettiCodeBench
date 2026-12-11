# Round 19: Honour default factories

Omit an absent field that declares a default factory so the dataclass calls it.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({}, Bucket) == Bucket([])
- assert unstructure(Bucket([1])) == {"items": [1]}

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
