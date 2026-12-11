# Round 25: Project list annotations as arrays

Map a `list[T]` annotation to `{'type': 'array', 'items': <schema for T>}`, applying the same scalar and nested list mapping recursively. Other annotations keep their existing behavior; do not infer element types from runtime values.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `tags: list[str]` becomes `{'type': 'array', 'items': {'type': 'string'}}`.
- `grid: list[list[int]]` nests an array inside `items`.

Errors and side effects:
Only declared `list` annotations are mapped; sets, tuples, and bare containers are not guessed in this round.
