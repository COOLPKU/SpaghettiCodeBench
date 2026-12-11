# Round 17: Sort names inside from imports

Sort from-import names lexically by original name, then alias, retaining alias bindings. This deliberately extends the earlier from-name order contract.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Sort from-import names lexically by original name, then alias, retaining alias bindings. This deliberately extends the earlier from-name order contract.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
