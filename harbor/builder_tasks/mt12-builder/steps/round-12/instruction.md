# Round 12: Report missing required keys

Add `fieldwire.missing_required(type_or_instance, keys, *, encoded=False)`. Consume the `keys` iterable once and return the Python names of required fields whose selected key (Python name, or encoded alias when `encoded=True`) is absent, in declaration order. Fields with literal or factory defaults are never reported. Factories are never called.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- With required `item_id` and defaulted `count`/`note`, `missing_required(Entry, [])` returns `('item_id',)`.
- Duplicate or generator inputs are consumed once: `encoded=True` over a generator of `('status',)` reports `('item_id',)` while `('itemId',)` reports nothing.

Errors and side effects:
Input iterables are consumed once. A defaulted field is never reported and factories never run.
