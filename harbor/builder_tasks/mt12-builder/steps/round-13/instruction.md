# Round 13: Detect unrecognized input keys

Add `fieldwire.unexpected_fields(type_or_instance, keys, *, encoded=False)`. Return the input keys that are outside the selected name domain, preserving input order. Compare against Python names by default or encoded aliases when `encoded=True`. Consume the input iterable once and raise TypeError for non-model targets.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- For a model with alias `itemId`, `unexpected_fields(Item, ['itemId', 'extra'])` returns both keys because the Python domain is selected; with `encoded=True` it returns `('extra',)`.
- Generator input keeps input order: `('other', 'item_id', 'later')` yields `('other', 'later')`.

Errors and side effects:
Keys are checked by hashable membership; the iterable is consumed once. Non-model inputs raise TypeError.
