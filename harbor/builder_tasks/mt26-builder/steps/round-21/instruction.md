# Round 21: Read many files in input order

Add `read_many(paths)` returning ordered `(original_path, bytes)` pairs. Duplicate paths are retained and each value is a complete binary read. Missing files and policy violations propagate from the underlying read.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_many(['a.txt', 'b.txt', 'a.txt'])` returns three pairs in that order.
- A missing path raises `FileNotFoundError`.

Errors and side effects:
No deduplication, sorting, or caching; reads happen in input order.
