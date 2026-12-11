# Round 39: Suppress bodyless response bytes

`prepare` returns an empty payload for HEAD requests and bodyless statuses while still reporting the representation length.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- HEAD returns b""
- Content-Length still describes the representation
- 204 returns b""

Errors and side effects:
Headers are still produced for the suppressed response.
