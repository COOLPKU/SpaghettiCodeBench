# Round 28: Reference nested models through $defs

Map a field annotated directly with a dataclass class to `{'$ref': '#/$defs/<ClassName>'}` and add that class's object schema to `$defs`. Do not inline the nested definition. Repeated references to the same class share one definition, and class names are assumed unique within the projection.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A parent field of type `Child` becomes `{'$ref': '#/$defs/Child'}` and `$defs['Child']['properties']` describes the child fields.
- A `list[Child]` field becomes an array whose `items` is the same reference.

Errors and side effects:
`$defs` is added only when at least one component exists. Neither the model nor the definitions mapping is shared with the caller.
