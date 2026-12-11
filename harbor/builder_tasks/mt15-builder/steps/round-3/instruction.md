# Round 3: Keep module docstrings

Accept an initial string docstring and keep it before the sorted module import block. Its original quote spelling and contents remain unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept an initial string docstring and keep it before the sorted module import block. Its original quote spelling and contents remain unchanged.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
