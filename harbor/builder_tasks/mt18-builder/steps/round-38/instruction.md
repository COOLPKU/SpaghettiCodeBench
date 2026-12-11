# Round 38: Unstructure a tagged variant

Emit the configured tag and the unstructured variant payload when unstructuring a tagged wrapper.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert unstructure(Pet(Cat(9))) == {"kind": "cat", "value": {"lives": 9}}

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
