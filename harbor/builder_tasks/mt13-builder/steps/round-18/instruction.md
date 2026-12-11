# Round 18: Cached body bytes

Add Request.body returning the cached raw body bytes. Repeated body reads and later form or JSON parsing reuse one read of wsgi.input; the stream is never consumed twice.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- request.body equals the declared bytes twice
- json() after body() performs no second stream read

Errors and side effects:
The stream read count stays at one across all body consumers.
