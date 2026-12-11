# Round 23: Read many files as text

Add `read_many_text(paths, *, encoding=None)` returning ordered `(original_path, str)` pairs. The encoding policy is the same as `read_text`, including the config default, and duplicates and source order are preserved.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Latin-1 config reads two occurrences of `latin.txt` as `'café'` each.
- An empty path list returns `[]`.

Errors and side effects:
Text decoding is applied per file; failures propagate `UnicodeDecodeError`.
