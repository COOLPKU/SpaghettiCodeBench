# Round 8: Registry membership and names

`name in registry` reports registration, and `registry.names` returns a fresh list of registered names in insertion order.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- 'beta' in registry is True and 'missing' is not
- registry.names == ['beta', 'alpha'] and the list is a copy

Errors and side effects:
- Mutating the returned names list does not affect the registry.
