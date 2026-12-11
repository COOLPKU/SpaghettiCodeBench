# Round 32: Schema extraction

Add get_params(schema): schema maps field names to option dicts using default, type, required, choices, source, aliases, casefold, many, min_items and max_items. Return a new dict in schema order with the earlier getter semantics; many=True selects list extraction. Unknown option keys raise ValueError and the schema is not mutated.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a two-field schema returns both converted values
- many=True returns a list for a repeated source

Errors and side effects:
The returned dict is new and ordered; option dicts are only read.
