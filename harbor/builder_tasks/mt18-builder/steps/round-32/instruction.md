# Round 32: Inspect defaulted external keys

Add defaulted_keys(cls): external keys of fields that declare a default or a default factory.

Preserve all earlier published behavior. Implement this in the product namespace `recordcraft`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert defaulted_keys(Label) == ("style",)
- assert defaulted_keys(Bucket) == ("items",)

Errors and side effects:
Invalid input raises StructureError (a ValueError) carrying message and path; input mappings and dataclass values are never mutated.
