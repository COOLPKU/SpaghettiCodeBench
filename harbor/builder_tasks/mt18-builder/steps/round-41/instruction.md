# Round 41: Default the union tag and payload keys

Default the discriminator and payload keys to "kind" and "value" when a variant wrapper omits __tag__ and __payload__.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"kind": "cat", "value": {"lives": 9}}, Bare).value == Cat(9)
- assert unstructure(Bare(Cat(9))) == {"kind": "cat", "value": {"lives": 9}}

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
