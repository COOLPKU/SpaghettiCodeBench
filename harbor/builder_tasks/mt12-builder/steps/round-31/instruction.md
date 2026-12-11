# Round 31: Project literal value sets to enums

Map `typing.Literal[...]` annotations to `{'enum': [...]}` preserving the declared order and values. Accept mixed JSON-scalar literal values without sorting or converting them.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `mode: typing.Literal['fast', 'slow']` becomes `{'enum': ['fast', 'slow']}`.
- `level: typing.Literal[1, 2]` keeps integer values in declared order.

Errors and side effects:
Literal values are copied into a new list; no sort or value coercion occurs.
