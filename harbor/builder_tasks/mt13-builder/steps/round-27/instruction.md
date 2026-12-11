# Round 27: Alias fallbacks

Add aliases=(), a list or tuple of alternative names. Within each source the primary name is tried first, then aliases; the first present key wins and there is no fallback after a conversion failure. Malformed aliases (non-string or empty) raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- aliases=("alt",) selects alt when the primary is absent
- an invalid primary value does not fall back to the alias

Errors and side effects:
Alias resolution happens per source before source precedence advances.
