# Round 7: Apply a camel-case rename style to a model

Add `fieldwire.wire(cls, *, rename=None)`, a class decorator that records a rename style on the dataclass and returns the same class. With `rename='camel'`, snake_case field names become lower camel case, leading underscores are stripped, and an explicit `encode_name` metadata value still wins. `rename=None` leaves names unchanged. Reject unsupported styles with ValueError and non-dataclass inputs with TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- On `item_id` with `wire(rename='camel')` the encoded name is `itemId`; `quantity` stays `quantity`.
- Explicit metadata still overrides the style.

Errors and side effects:
The decorator returns the original class object. Unsupported styles raise ValueError; non-dataclass inputs raise TypeError. Field order is unchanged.
