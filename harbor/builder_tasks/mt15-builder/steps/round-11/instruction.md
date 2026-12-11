# Round 11: Keep header comments

Accept arbitrary leading comment lines, including shebang and encoding cookies. Preserve them byte-for-byte above sorted imports. No file encoding conversion is performed by the string API.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept arbitrary leading comment lines, including shebang and encoding cookies. Preserve them byte-for-byte above sorted imports. No file encoding conversion is performed by the string API.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
