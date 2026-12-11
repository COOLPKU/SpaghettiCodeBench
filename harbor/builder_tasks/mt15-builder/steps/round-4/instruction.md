# Round 4: Keep future imports first

Accept from __future__ imports as a special fixed leading section before ordinary imports. Keep their original text unchanged and before runtime imports.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept from __future__ imports as a special fixed leading section before ordinary imports. Keep their original text unchanged and before runtime imports.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
