# Round 27: Check source without rewriting it

Expose needs_organizing(source, **options) -> bool by comparing organized text. Return False when output already matches and forward all supported organization options.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose needs_organizing(source, **options) -> bool by comparing organized text. Return False when output already matches and forward all supported organization options.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
