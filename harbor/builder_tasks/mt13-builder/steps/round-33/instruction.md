# Round 33: Stable list uniqueness

Add unique=False to list extraction and many fields: deduplicate accepted converted values by equality, keeping the first occurrence and supporting unhashable values. Scalar extraction does not accept the option.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- unique=True turns [1, 1, 2, 3, 2] into [1, 2, 3]
- unique=False keeps every accepted value

Errors and side effects:
Deduplication runs after conversion and choices and before cardinality.
