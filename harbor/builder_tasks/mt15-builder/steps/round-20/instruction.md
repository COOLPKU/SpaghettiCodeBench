# Round 20: Preserve compound import lines

Accept semicolon-separated import statements as explicitly unsupported formatting boundaries. Preserve the entire physical line exactly and do not duplicate it. Sort surrounding blocks independently.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept semicolon-separated import statements as explicitly unsupported formatting boundaries. Preserve the entire physical line exactly and do not duplicate it. Sort surrounding blocks independently.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
