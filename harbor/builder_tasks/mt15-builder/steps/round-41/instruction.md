# Round 41: Read explicitly encoded source files

Add encoding="utf-8" keyword to read_organized. Decode with exactly the requested Python codec before organizing; preserve newline bytes and leave the original file untouched. Do not infer codecs from cookies or silently fall back.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add encoding="utf-8" keyword to read_organized. Decode with exactly the requested Python codec before organizing; preserve newline bytes and leave the original file untouched. Do not infer codecs from cookies or silently fall back.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
