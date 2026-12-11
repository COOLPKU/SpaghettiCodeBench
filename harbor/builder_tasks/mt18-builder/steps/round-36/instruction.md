# Round 36: Report a missing union tag

Raise StructureError with the stable message "missing union tag" when the discriminator key is absent.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({}, Pet)
- assert e.value.message == "missing union tag"

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
