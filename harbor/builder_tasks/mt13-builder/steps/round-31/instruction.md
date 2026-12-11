# Round 31: Cookie parameter source

Add source="cookie": select from parsed cookies, exact by default and case-insensitive with casefold=True; list access preserves cookie order.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Token selects only the exact key by default
- casefold=True matches token and preserves order

Errors and side effects:
Cookie values are not decoded; the normal default/required policy applies.
