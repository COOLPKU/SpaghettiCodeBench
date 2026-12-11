# Round 34: List separator splitting

Add separator=None to list extraction and many fields: a nonempty string splits each selected string into segments before normalization, conversion, choices, uniqueness and cardinality, preserving empty segments; non-string items stay single items. Empty or non-string separators raise ValueError before reading data.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "a,b" with separator="," yields ["a", "b"]
- "c,,d" preserves the empty segment

Errors and side effects:
Splitting precedes every other list stage and only applies to string items.
