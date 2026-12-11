# Round 5: Expose field metadata as a fresh name-keyed mapping

Add `fieldwire.fields_dict(type_or_instance)` returning a new dictionary keyed by Python field names in declaration order, whose values are the same `FieldInfo` records that `fields` exposes. Aliases are not keys. Mutating the returned dictionary does not affect later calls. Raise TypeError for non-model inputs.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `list(fields_dict(Entry)) == ['account_id', 'note']` and `fields_dict(Entry)['account_id'].type is int`.
- Clearing the returned dict does not change a later `fields_dict(Entry)` result.

Errors and side effects:
The mapping is fresh per call; non-dataclass values raise TypeError.
