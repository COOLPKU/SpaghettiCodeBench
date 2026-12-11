# Round 15: Retain absent final newline

Accept source without a final newline. Preserve whether the complete source ends with a newline after sorting; imports before trailing code still need a separating newline.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept source without a final newline. Preserve whether the complete source ends with a newline after sorting; imports before trailing code still need a separating newline.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
