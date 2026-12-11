# Round 29: Read source from text stream

Expose organize_stream(stream, **options) -> str. Read remaining text from the current cursor; consume but never close or write the caller stream. Forward organization options.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose organize_stream(stream, **options) -> str. Read remaining text from the current cursor; consume but never close or write the caller stream. Forward organization options.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
