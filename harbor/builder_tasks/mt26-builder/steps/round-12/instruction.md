# Round 12: Expose an absolute file URI

Add `file_uri(path)` returning the absolute `file://` URI for an existing file using `Path.as_uri()`. Spaces and other characters are percent-encoded by the standard library. Missing targets raise `FileNotFoundError`; escaping targets raise `RootEscapeError`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.file_uri('space name.txt') == (root.root / 'space name.txt').as_uri()`.
- The URI ends with `space%20name.txt`.

Errors and side effects:
No network access and no file writes; only an existing file is described.
