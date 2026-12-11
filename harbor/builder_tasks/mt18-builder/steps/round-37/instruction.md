# Round 37: Report the discriminator path

Store the configured tag key in the error path when the discriminator is absent.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({}, Pet)
- assert e.value.path == ("kind",)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
