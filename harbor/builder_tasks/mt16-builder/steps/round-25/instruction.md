# Round 25: Load environment overrides

from_env() maps prefixed environment names to settings and ignores unrelated variables.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- ISORT_LINE_LENGTH=89 resolves to 89

Errors and side effects:
- ValueError for unknown matching names.
