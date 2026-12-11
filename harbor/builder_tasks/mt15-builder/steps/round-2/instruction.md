# Round 2: Accept source without imports

Extend organize to return source without module-level imports unchanged, including an empty string and simple assignments. No source execution.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Extend organize to return source without module-level imports unchanged, including an empty string and simple assignments. No source execution.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
