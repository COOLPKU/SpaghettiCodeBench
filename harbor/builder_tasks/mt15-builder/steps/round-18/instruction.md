# Round 18: Normalize parenthesized from imports

Accept comment-free parenthesized multiline from-imports and render their sorted names as one canonical single line. Backslash continuations follow the same AST-based path. Preserve surrounding source.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept comment-free parenthesized multiline from-imports and render their sorted names as one canonical single line. Backslash continuations follow the same AST-based path. Preserve surrounding source.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
