# Round 41: Validate local reference targets in a schema document

Add `fieldwire.validate_local_refs(schema)` walking every mapping and list in the document. For each string `$ref`, a reference must start with `#` and its pointer suffix must resolve inside the same document. Return a tuple of unresolved or external reference strings in document order, deduplicated by occurrence; return an empty tuple when all references resolve. Do not mutate the document and do not fetch remote documents.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A document whose `$defs` contains `{'$ref': '#/$defs/Missing'}` and an external `'https://example.org/schema'` returns `('#/$defs/Missing', 'https://example.org/schema')`.
- `{'$ref': '#'}` resolves and contributes nothing.

Errors and side effects:
Dangling and external references are reported, not raised. Default/example payloads are not interpreted specially in this bounded slice.
