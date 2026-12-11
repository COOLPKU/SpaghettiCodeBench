# Round 28: Set the content type

`set_content_type` stores a `Content-Type` field and rejects CR or LF injection.

Preserve all earlier published behavior. Implement this in the product namespace `tornado_core`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "text/plain" is readable as content-type
- "text/plain\r\nX: y" raises ValueError

Errors and side effects:
A rejected media type leaves headers unchanged.
