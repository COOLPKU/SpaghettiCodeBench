# Round 26: Project nullable unions with anyOf

Map `X | None` and `typing.Optional[X]` to `{'anyOf': [<schema for X>, {'type': 'null'}]}`, preserving the declared argument order and applying the item schema recursively.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `count: int | None` becomes `{'anyOf': [{'type': 'integer'}, {'type': 'null'}]}`.
- `note: typing.Optional[str]` produces the same shape with a string branch.

Errors and side effects:
Union branch order follows the annotation. Non-optional unions are not given special handling beyond this shape.
