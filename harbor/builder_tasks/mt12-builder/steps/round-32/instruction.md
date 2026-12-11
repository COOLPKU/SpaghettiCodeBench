# Round 32: Name the offending field for unsupported annotations

When projection encounters an unsupported annotation, raise ValueError whose message contains the Python field name. A nested failure must still expose the nested field name even though it is reached through a parent field.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A field `payload: object` raises ValueError mentioning `payload`.
- A parent holding a child with `flag: complex` raises ValueError mentioning `flag`.

Errors and side effects:
The exception type stays ValueError; no partial schema is returned and no model is instantiated.
