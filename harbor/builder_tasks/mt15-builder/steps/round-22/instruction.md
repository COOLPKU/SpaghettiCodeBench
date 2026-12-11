# Round 22: Optionally remove identical duplicates

Add organize(..., unique=False). Default retains duplicate statements. With unique=True remove identical rendered import statements only within one contiguous supported block; never deduplicate across barriers or code.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add organize(..., unique=False). Default retains duplicate statements. With unique=True remove identical rendered import statements only within one contiguous supported block; never deduplicate across barriers or code.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
