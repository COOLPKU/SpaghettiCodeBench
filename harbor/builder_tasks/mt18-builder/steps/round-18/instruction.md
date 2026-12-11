# Round 18: Honour dataclass defaults

Omit an absent field that declares a dataclass default so the constructor supplies it.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"name": "N"}, Label) == Label("N", "plain")
- assert structure({"name": "N", "style": "x"}, Label) == Label("N", "x")

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
