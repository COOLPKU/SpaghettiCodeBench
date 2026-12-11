# Round 41: Verify files against a manifest

Add `verify_manifest(entries)` returning the `path` values whose current size or SHA-256 differs from the supplied entry, in manifest order and once per entry. A path that no longer exists is also a mismatch. An unchanged manifest returns `[]`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A manifest from `build_manifest` verifies as `[]`.
- A wrong size or SHA-256 reports that path; deleting the file reports it too.

Errors and side effects:
Read-only verification; no repair, cache update, or file modification.
