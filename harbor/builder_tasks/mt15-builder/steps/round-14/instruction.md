# Round 14: Preserve executable boundaries

Accept executable module statements interleaved with imports. Keep each statement unchanged; organize blocks on each side independently without relocating imports across code.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Accept executable module statements interleaved with imports. Keep each statement unchanged; organize blocks on each side independently without relocating imports across code.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
