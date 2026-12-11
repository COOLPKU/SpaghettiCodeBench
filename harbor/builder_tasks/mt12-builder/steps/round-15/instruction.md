# Round 15: Build a model from a Python-name mapping

Add `fieldwire.from_mapping(cls, mapping)`. Require `mapping` to implement the mapping interface, read keys as Python field names, pass supplied values through unchanged, ignore unrecognized keys, and construct the model. Raise TypeError for a non-mapping and ValueError listing missing required field names.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `from_mapping(Entry, {'item_id': 4}) == Entry(4)` for a model with defaulted `note`.
- Unknown keys are ignored: `from_mapping(Entry, {'item_id': 2, 'extra': 1})` still builds `Entry(2)`.

Errors and side effects:
Missing required fields raise ValueError; sequence-of-pairs input raises TypeError. Supplied values are not copied or converted.
