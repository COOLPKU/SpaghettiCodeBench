# Round 34: Resolve array indices in pointers

Extend pointer resolution to arrays. A segment after entering a list must be a canonical non-negative decimal index: `0` or a nonzero-leading digit string. Return the indexed value; an index at or beyond the length raises IndexError. `-`, signed, leading-zero, fractional, empty, and non-ASCII-digit tokens raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `fieldwire`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `resolve_pointer({'values': ['first', {'deep': True}]}, '/values/1/deep') is True`.
- Index `2` on a two-element list raises IndexError; `01`, `-1`, and `-` raise ValueError.

Errors and side effects:
Indices are normalized only through canonical decimal parsing. The document is not modified.
