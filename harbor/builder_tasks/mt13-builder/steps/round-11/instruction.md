# Round 11: Query string multi-values

Add MultiValues and Request.query: split QUERY_STRING on "&", split each part on the first "=", skip empty segments, and preserve encounter order and repeats. MultiValues.get returns the first value or default, getlist returns all values, an empty string stays distinct from absence, and items lists pairs in order.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- "a=1&a=2&b=" gives getlist("a") == ["1", "2"]
- get("b") == "" while get("c", "d") == "d"

Errors and side effects:
Parsing is read-only and does not decode percent escapes yet.
