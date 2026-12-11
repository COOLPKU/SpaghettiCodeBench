# Round 1: Bind a data root

Add `DataRoot(root, *, symlinks='deny', config=None)` in the `datashelf` namespace. It stores the resolved absolute directory in the read-only `root` property. A missing root raises `FileNotFoundError`, a non-directory raises `NotADirectoryError`, and a symlink policy other than the default `'deny'` raises `ValueError` until that policy is added later.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `DataRoot(tmp_path).root == tmp_path.resolve()`.
- `DataRoot(tmp_path / 'missing')` raises `FileNotFoundError`.

Errors and side effects:
Construction never writes files; missing and non-directory roots fail before any read.
