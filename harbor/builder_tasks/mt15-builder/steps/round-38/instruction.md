# Round 38: Inspect physical line intervals

Add include_lines=False to find_imports. Each record receives lines=(start,end), 1-based inclusive physical statement coordinates. A multiline from-import spans all its physical lines; repeated plain aliases share their statement span.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add include_lines=False to find_imports. Each record receives lines=(start,end), 1-based inclusive physical statement coordinates. A multiline from-import spans all its physical lines; repeated plain aliases share their statement span.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
