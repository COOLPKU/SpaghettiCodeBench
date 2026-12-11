# Round 32: Write local UTF-8 source

Expose organize_file(path, **options) -> bool changed. Read and parse completely before writing; write only if changed. This bounded API writes one local regular file and is not an atomic multi-file transaction.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose organize_file(path, **options) -> bool changed. Read and parse completely before writing; write only if changed. This bounded API writes one local regular file and is not an atomic multi-file transaction.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
