# Round 2: Resolve confined relative paths

Add `resolve(path)` to `DataRoot`. Relative string or path-like targets resolve beneath `root`; `.` resolves to the root itself. Absolute targets and targets that escape through `..` raise `RootEscapeError`, a `ValueError` subclass whose `path` attribute preserves the original argument. Resolution is lexical at this round and does not open the file.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.resolve('nested/file.txt') == root.root / 'nested' / 'file.txt'`.
- `root.resolve('../outside.txt')` raises `RootEscapeError` with `.path == '../outside.txt'`.

Errors and side effects:
Escaping targets are rejected before filesystem access; no files are created.
