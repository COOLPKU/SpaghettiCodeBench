# Round 20: Ignore non-init fields

Skip init=False fields when constructing while still tolerating their external key in the input.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert structure({"ident": 1, "stamp": "x"}, Ticket) == Ticket(1)
- assert structure({"ident": 1}, Ticket) == Ticket(1)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
