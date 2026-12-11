# Round 33: Expose JSON Lines diagnostics

Define `JSONLDecodeError(ValueError)` with public `line_number` and `cause` attributes. Its message names the one-based physical line and includes the original cause text. The class is the declared diagnostic for malformed JSON Lines records.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `JSONLDecodeError(7, ValueError('boom')).line_number == 7` and `.cause` is the original error.
- The rendered message contains both `line 7` and `boom`.

Errors and side effects:
Pure value object; no file access and no mutation of the cause.
