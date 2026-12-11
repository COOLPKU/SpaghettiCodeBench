# Round 39: Optionally restore stream cursor

Add restore_position=False to organize_stream. When true, save tell() and restore seek() in finally including parse failure; require a seekable stream and propagate seek/tell errors. Never close it. Default consuming behavior remains.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add restore_position=False to organize_stream. When true, save tell() and restore seek() in finally including parse failure; require a seekable stream and propagate seek/tell errors. Never close it. Default consuming behavior remains.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
