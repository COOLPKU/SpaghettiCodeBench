# Round 34: Report unsupported import spans

Expose unsupported_spans(source) -> tuple[(start_line, end_line), ...], 1-based inclusive, for top-level star imports, semicolon compounds and commented multiline imports. Deduplicate same physical spans and preserve source order.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose unsupported_spans(source) -> tuple[(start_line, end_line), ...], 1-based inclusive, for top-level star imports, semicolon compounds and commented multiline imports. Deduplicate same physical spans and preserve source order.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
