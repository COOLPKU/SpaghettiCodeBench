# Round 4: JSON response normalization

Add Response.json(data, status=200, headers=None) encoding compact JSON with separators (",", ":") and ensure_ascii=False, and setting Content-Type to "application/json". Dict insertion order determines the body bytes.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Response.json({"a": 1}).body == b'{"a":1}'
- Content-Type is "application/json"

Errors and side effects:
No HTML wrapping and no trailing newline; start_response sees the JSON content type.
