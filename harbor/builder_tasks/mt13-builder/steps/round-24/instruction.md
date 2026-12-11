# Round 24: List parameter cardinality

Add get_param_list(name, default=None, *, source="query", required=False, min_items=None, max_items=None): return every value in order or default when absent. Cardinality bounds apply to a present list and raise BadRequest when violated; invalid configuration (bool, negative, non-integer, or minimum above maximum) raises ValueError before reading data. Required absence raises BadRequest.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- get_param_list("a") == ["1", "2"] for a=1&a=2
- min_items=3 on a two-value list raises BadRequest

Errors and side effects:
Bounds are checked after selection; absent optional lists return the default without a cardinality error.
