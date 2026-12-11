# Round 14: Identify defaults that apply to omitted keys

Add `fieldwire.defaulted_fields(type_or_instance, keys, *, encoded=False)`. Return the Python names of fields that have a default (literal or factory) and whose selected key is absent from `keys`, in declaration order. Interpret keys as Python names by default or encoded aliases when `encoded=True`. Never invoke default factories.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- With `code` defaulting to `'N'` and `events` using a factory, `defaulted_fields(Item, ['id'])` returns `('code', 'events')` and the factory is not called.
- With alias `displayName` present, only fields omitted in that domain are reported.

Errors and side effects:
Factories are never invoked. Input iterables are consumed once. Non-model inputs raise TypeError through `fields`.
