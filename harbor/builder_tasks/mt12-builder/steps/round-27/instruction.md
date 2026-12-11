# Round 27: Project typed mappings as objects

Map a `dict[str, T]` annotation to `{'type': 'object', 'additionalProperties': <schema for T>}`. Supporting other key types or mapping subclasses is outside this round.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `scores: dict[str, int]` becomes `{'type': 'object', 'additionalProperties': {'type': 'integer'}}`.
- A mapping of lists nests array items under `additionalProperties`.

Errors and side effects:
Only `dict[str, T]` is mapped; key schemas are not emitted.
