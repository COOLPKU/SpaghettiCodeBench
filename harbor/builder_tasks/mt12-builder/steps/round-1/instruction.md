# Round 1: Describe dataclass fields in declaration order

Provide `fieldwire.fields(cls)` returning a tuple of frozen `FieldInfo` records in declaration order. `FieldInfo` exposes `name`, `type`, `default`, and `default_factory`. A field without a literal default or default factory reports `dataclasses.MISSING` in both slots. Accept a dataclass class and raise TypeError for any other input; never instantiate the model.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For `@dataclass class Entry: item_id: int; note: str = 'n'`, `[f.name for f in fields(Entry)] == ['item_id', 'note']`.
- `fields(Entry)[0].default is dataclasses.MISSING` and `fields(Entry)[1].default == 'n'`.

Errors and side effects:
`fields(dict)` and any non-dataclass class raise TypeError. Introspection does not mutate the class or invoke default factories.
