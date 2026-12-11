# Round 35: Inspect top-level imported modules

Expose find_imports(source) -> list[dict]. Emit one record {module: str} per plain-import alias and one per from-import statement; preserve physical input order, include future/star/unsupported statements, exclude nested imports.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose find_imports(source) -> list[dict]. Emit one record {module: str} per plain-import alias and one per from-import statement; preserve physical input order, include future/star/unsupported statements, exclude nested imports.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
