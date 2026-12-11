# Round 10: Keep trailing comments attached

Accept single-line trailing comments on imports. When an import moves, move its comment with it; normalize spacing before the comment to two spaces but preserve comment text.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept single-line trailing comments on imports. When an import moves, move its comment with it; normalize spacing before the comment to two spaces but preserve comment text.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
