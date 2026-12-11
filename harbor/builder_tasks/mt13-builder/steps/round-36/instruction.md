# Round 36: Unknown parameter rejection

Extend get_params with unknown="ignore" or "raise": raise rejects any key present in a configured query, form, cookie or JSON source that is neither a field nor an alias; invalid policies raise ValueError. Header sources are not scanned.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- get_params({"known": {}}, unknown="raise") on ?known=1&extra=2 raises BadRequest
- a declared alias stops the key from being unknown

Errors and side effects:
Nothing is extracted when an unknown key is rejected; ignore remains the default.
