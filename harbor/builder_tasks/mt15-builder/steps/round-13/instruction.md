# Round 13: Preserve nested suites

Accept functions, classes and conditional suites; leave nested imports and suite text untouched. Only contiguous top-level import blocks are organized.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept functions, classes and conditional suites; leave nested imports and suite text untouched. Only contiguous top-level import blocks are organized.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
