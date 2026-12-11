# Round 33: Return immutable result records

Expose frozen dataclass Result(source: str, changed: bool) and organize_result(source, **options). The source field is organized output; changed compares it to input.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose frozen dataclass Result(source: str, changed: bool) and organize_result(source, **options). The source field is organized output; changed compares it to input.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
