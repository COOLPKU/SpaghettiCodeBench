# Round 16: Unstructure nested records

Recursively turn nested dataclass values into plain mappings when unstructuring.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert unstructure(Customer(Address(12))) == {"address": {"zip": 12}}

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
