# Round 28: Preview unified diff

Expose diff(source, **options) -> str. Return stdlib unified diff with before.py/after.py headers, or empty string for unchanged source. Do not write to stdout or files.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose diff(source, **options) -> str. Return stdlib unified diff with before.py/after.py headers, or empty string for unchanged source. Do not write to stdout or files.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
