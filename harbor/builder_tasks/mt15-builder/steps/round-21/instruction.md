# Round 21: Preserve star import boundaries

Accept from-module star imports but preserve their text and use them as barriers. Do not sort imports across a star import or attempt to expand it.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept from-module star imports but preserve their text and use them as barriers. Do not sort imports across a star import or attempt to expand it.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
