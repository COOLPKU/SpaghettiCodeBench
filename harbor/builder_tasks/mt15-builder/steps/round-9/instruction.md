# Round 9: Support relative from imports

Accept relative from-import levels and preserve every leading dot, including from . import name. Lexical ordering remains unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept relative from-import levels and preserve every leading dot, including from . import name. Lexical ordering remains unchanged.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
