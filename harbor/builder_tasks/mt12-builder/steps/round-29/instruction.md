# Round 29: Terminate cyclic model annotations

When a dataclass annotation is already being expanded, emit its `$ref` instead of recursing again. A root whose definition is referenced by a self or mutual cycle is placed in `$defs`; a non-cyclic root is not added to `$defs`. Repeated references to one component keep a single definition.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A node whose `next` field references its own class yields `{'anyOf': [{'$ref': '#/$defs/Node'}, {'type': 'null'}]}` and `$defs['Node']` mirrors the root properties.
- A non-recursive parent keeps only its nested children in `$defs`.

Errors and side effects:
Projection terminates for cycles. The returned document is newly built and no shared definition is reused between calls.
