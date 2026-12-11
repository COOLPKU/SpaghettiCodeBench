# Round 34: Structure a tagged variant

Dispatch a record declared with __variants__, __tag__, and __payload__ on the tag value and build the wrapper around the selected variant.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"kind": "cat", "value": {"lives": 9}}, Pet) == Pet(Cat(9))

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
