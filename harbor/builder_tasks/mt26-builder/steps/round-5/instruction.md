# Round 5: Copy configuration on construction

Add the read-only `config` property. The constructor recursively copies the supplied mapping, and each `config` access returns a fresh deep copy. Mutating the caller's mapping or a returned snapshot cannot change the root or a later snapshot. No config means an empty mapping.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.config == {'encoding': 'utf-8', 'nested': {'items': [1, 2]}}` for the same input.
- Appending to `root.config['nested']['items']` does not affect the next snapshot.

Errors and side effects:
Config is copied, never shared; construction performs no I/O beyond root validation.
