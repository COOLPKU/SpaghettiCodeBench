# Round 32: Ignore non-HTTP scopes for body limits

A non-HTTP scope is forwarded with the original `receive` callable, so lifespan or other scopes are not counted against the body limit.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A `lifespan` scope reaches the app with the identical `receive` object.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
