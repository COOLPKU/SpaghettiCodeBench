# Round 25: Reject dataclass classes in unstructure

Reject a dataclass class (rather than an instance) as unstructure input.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: unstructure(Sample)
- assert e.value.message == "value must be a dataclass instance"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
