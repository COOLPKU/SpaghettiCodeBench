# Round 31: Inspect required external keys

Add required_keys(cls): external keys of init fields that declare neither a default nor a factory, in declaration order.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert required_keys(Sample) == ("count",)
- assert required_keys(User) == ("user_id",)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
