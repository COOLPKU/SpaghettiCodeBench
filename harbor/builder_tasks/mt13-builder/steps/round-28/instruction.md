# Round 28: Case-insensitive parameter names

Add casefold=False to both getters. When true, query and form keys match case-insensitively while ordering and first-match semantics are unchanged. Header names are always case-insensitive.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- casefold=True matches Name for name
- casefold=False treats Name as a different key

Errors and side effects:
The original key spelling is never rewritten in the underlying mapping.
