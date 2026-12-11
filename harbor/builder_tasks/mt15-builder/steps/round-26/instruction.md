# Round 26: Configure wrapped alias indentation

Add indent=4 positive integer keyword controlling spaces before wrapped aliases. This affects only line_length-triggered wrapping; no general formatter is introduced.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add indent=4 positive integer keyword controlling spaces before wrapped aliases. This affects only line_length-triggered wrapping; no general formatter is introduced.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
