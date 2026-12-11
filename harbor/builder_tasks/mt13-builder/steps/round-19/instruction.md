# Round 19: Scalar query parameter with default

Add Request.get_param(name, default=None, *, source="query") returning the first raw value for the name or default when absent. An empty string is present. Unknown source names raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- get_param("a") == "1" for a=1&a=2
- get_param("c", "d") == "d"

Errors and side effects:
Selection does not mutate the query mapping; a bad source name raises ValueError.
