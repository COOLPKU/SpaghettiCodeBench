# Round 3: Deny symlinks by default

Add `SymlinkPolicyError` and enforce the default `symlinks='deny'` policy in `resolve`. If the final component or any intermediate component of a target is a symbolic link, `resolve` raises `SymlinkPolicyError` carrying the original target path. Other policy strings raise `ValueError` at construction.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A regular file resolves normally while `link.txt` pointing at it raises `SymlinkPolicyError`.
- `DataRoot(tmp_path, symlinks='unknown')` raises `ValueError`.

Errors and side effects:
Denied symlinks are never followed or opened; the error is deterministic and read-only.
