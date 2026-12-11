# Round 19: Preserve commented multiline imports

Accept multiline imports containing comments but explicitly do not reformat them. Preserve that entire statement byte-for-byte as a block boundary; organize neighboring plain import blocks independently.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept multiline imports containing comments but explicitly do not reformat them. Preserve that entire statement byte-for-byte as a block boundary; organize neighboring plain import blocks independently.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
