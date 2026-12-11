# Round 38: Summarize one file

Add `file_summary(path)` returning exactly `path`, raw byte `size`, SHA-256 `sha256`, and physical `lines`. Use one raw-byte pass; a final unterminated nonempty line counts once, and empty content has zero lines. `path` is the original argument as text.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.file_summary('data.txt')` for `b'a\nb'` reports size 3 and lines 2.
- An empty file reports `size == 0` and `lines == 0`.

Errors and side effects:
Read-only single pass; the digest is always SHA-256 for this summary.
