# Round 38: Attach the gzip representation

`prepare` gzips an eligible payload and records `Content-Encoding` plus a merged `Vary` field.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- accepted gzip compresses the body
- Content-Length describes the compressed bytes
- Vary contains Accept-Encoding

Errors and side effects:
The returned body decompresses to the original payload.
