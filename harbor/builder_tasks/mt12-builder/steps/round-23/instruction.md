# Round 23: Project a dataclass to an object JSON Schema

Add `fieldwire.json_schema(cls, *, title=None)` returning a JSON-Schema object dictionary with `title` (defaulting to the class name), `type: 'object'`, and a declaration-ordered `properties` mapping. Map `str` to `string`, `bool` to `boolean`, `int` to `integer`, and `float` to `number`. Raise TypeError for non-model input.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A row with `item_id: int`, `title: str`, `ratio: float`, `active: bool` yields property schemas `{'type': 'integer'}`, `{'type': 'string'}`, `{'type': 'number'}`, `{'type': 'boolean'}`.
- `json_schema(Row)['title'] == 'Row'`.

Errors and side effects:
`bool` is checked before `int`; property order follows declaration. TypeError for non-dataclass input.
