# Round 17: Set preflight max age

Successful preflight responses include `access-control-max-age` with the configured integer `max_age` rendered in decimal.

Preserve all earlier published behavior. Implement this in the product namespace `edgeflow`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `max_age=120` adds `(b'access-control-max-age', b'120')` to a successful preflight.

Errors and side effects:
Middleware forwards captured ASGI messages in-process; no sockets, files or global state are used.
