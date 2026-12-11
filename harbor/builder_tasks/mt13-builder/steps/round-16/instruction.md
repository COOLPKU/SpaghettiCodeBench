# Round 16: Body length validation and limits

Validate the declared body length: non-integer or negative CONTENT_LENGTH raises BadRequest with status 400, a declared length above max_body raises BadRequest with status 413 without reading the stream, and a length exactly equal to max_body is accepted.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- CONTENT_LENGTH "abc" raises BadRequest with status 400
- a declared 99 bytes with max_body=10 raises status 413

Errors and side effects:
An oversized declaration is rejected before any stream read; the exact limit is inclusive.
