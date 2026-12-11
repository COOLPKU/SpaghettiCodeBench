# Round 36: Compress a payload deterministically

`gzip_bytes` returns a deterministic gzip member produced by the standard library.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- the output round-trips through gzip.decompress
- repeated calls are identical

Errors and side effects:
An empty payload still produces a valid member.
