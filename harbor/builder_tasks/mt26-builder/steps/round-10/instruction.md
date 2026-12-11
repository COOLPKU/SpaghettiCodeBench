# Round 10: Describe a target with metadata

Add `metadata(path)` returning a mapping with exactly `path`, `size`, and `kind`. `path` is the original argument as text, files have their byte size and `kind='file'`, directories have `size=None` and `kind='directory'`. Missing targets raise `FileNotFoundError`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.metadata('data.bin') == {'path': 'data.bin', 'size': 6, 'kind': 'file'}`.
- `root.metadata('nested') == {'path': 'nested', 'size': None, 'kind': 'directory'}`.

Errors and side effects:
Read-only stat; root and symlink policy apply before the stat.
