# Round 7: Support simple from imports

Accept absolute single-line from-import statements without aliases. Place plain imports before from-imports; sort from-imports by module. Retain original from-name order until round 17.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept absolute single-line from-import statements without aliases. Place plain imports before from-imports; sort from-imports by module. Retain original from-name order until round 17.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
