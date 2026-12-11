# Round 30: Expose body limit error details

`BodyTooLarge` records the configured limit on its `limit` attribute in addition to its message.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `BodyTooLarge(5).limit == 5` when raised by a middleware built with `limit=5`.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
