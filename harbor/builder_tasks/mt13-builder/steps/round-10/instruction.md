# Round 10: Request method and path

Add Request(environ, max_body=1048576) reading REQUEST_METHOD (default GET, uppercased) and PATH_INFO (missing or empty becomes "/"). It stores environ but performs no parsing yet.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Request({}) has method "GET" and path "/"
- REQUEST_METHOD "post" becomes "POST"

Errors and side effects:
environ is stored, not mutated; no body or query access yet.
