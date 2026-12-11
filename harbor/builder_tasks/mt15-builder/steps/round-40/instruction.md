# Round 40: Expose a stable parse-error type

Expose SourceError(SyntaxError). organize and wrappers using it now raise SourceError for syntax errors, chaining the original SyntaxError. Valid behavior and direct inspection API exceptions are unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Expose SourceError(SyntaxError). organize and wrappers using it now raise SourceError for syntax errors, chaining the original SyntaxError. Valid behavior and direct inspection API exceptions are unchanged.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
