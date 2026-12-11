# Round 17: JSON request bodies

Add Request.json(): parse the cached body as JSON when the media type is "application/json" (parameters allowed) and return the decoded value. Wrong content type, an empty body, undecodable UTF-8 and invalid JSON raise BadRequest. Media-type comparison ignores case and parameters.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- b'{"a": 1}' decodes to {"a": 1}
- a text/plain body raises BadRequest

Errors and side effects:
The decoded value is cached; failures raise BadRequest rather than leaking json.JSONDecodeError.
