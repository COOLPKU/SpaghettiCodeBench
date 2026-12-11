# Round 30: Write organized text to stream

Expose write_organized(source, stream, **options) -> bool changed. Write organized text once at current stream cursor. Leave the stream open. Return whether output differs from input.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose write_organized(source, stream, **options) -> bool changed. Write organized text once at current stream cursor. Leave the stream open. Return whether output differs from input.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
