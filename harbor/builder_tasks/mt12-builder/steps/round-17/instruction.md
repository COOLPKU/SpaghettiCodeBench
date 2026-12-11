# Round 17: Reject extra mapping keys in strict mode

Extend `from_mapping` with `strict=False`. With `strict=True`, raise ValueError when the input contains keys outside the selected name domain, mentioning the unexpected keys in input order. `strict=False` keeps the ignore-unknown behavior. Missing required fields and alias collisions keep their existing ValueError behavior.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `from_mapping(Entry, {'item_id': 1, 'extra': 2}, strict=True)` raises ValueError; the same call without `strict` builds `Entry(1)`.
- `from_mapping(Aliased, {'itemId': 3}, encoded=True, strict=True)` accepts the alias.

Errors and side effects:
Strict errors are ValueError and report keys in input order. Non-mapping input still raises TypeError; required-field errors are unchanged.
