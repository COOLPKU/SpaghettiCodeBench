# Round 36: Filter inspected module prefixes

Add module_prefix=None keyword to find_imports. Match an exact module or dotted descendant, not mere string prefix (pkg matches pkg.sub, not pkgextra). Preserve result order.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add module_prefix=None keyword to find_imports. Match an exact module or dotted descendant, not mere string prefix (pkg matches pkg.sub, not pkgextra). Preserve result order.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
