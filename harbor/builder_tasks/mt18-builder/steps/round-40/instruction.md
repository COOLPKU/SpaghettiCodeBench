# Round 40: Prefix payload error paths

Prefix variant payload errors with the configured payload key.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- with pytest.raises(StructureError) as e: structure({"kind": "cat", "value": {"lives": "x"}}, Pet)
- assert e.value.path == ("value", "lives")

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
