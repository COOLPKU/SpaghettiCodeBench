# Round 31: Read local UTF-8 source

Expose read_organized(path, **options) -> str for str or Path paths. Decode UTF-8 preserving newline bytes; return organized text without modifying the file. Propagate I/O and decode errors.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose read_organized(path, **options) -> str for str or Path paths. Decode UTF-8 preserving newline bytes; return organized text without modifying the file. Propagate I/O and decode errors.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
