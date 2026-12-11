# Round 40: Build an ordered identity manifest

Add `build_manifest(paths)` returning ordered mappings containing only `path`, `size`, and `sha256` for each path. `lines` and any other summary field are omitted; duplicates and input order are preserved.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `set(root.build_manifest(['data.txt'])[0]) == {'path', 'size', 'sha256'}`.
- The manifest paths equal the input path order.

Errors and side effects:
Read-only; the manifest is returned in memory and not written to disk.
