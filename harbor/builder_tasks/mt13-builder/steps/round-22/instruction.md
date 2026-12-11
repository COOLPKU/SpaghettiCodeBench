# Round 22: Conversion callables

Add type=None, a callable applied once to the selected raw value. ValueError or TypeError from the callable follow the invalid-value policy: optional returns default, required raises BadRequest; other exceptions propagate. Missing values never invoke the callable.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- get_param("n", type=int) == 5 for n=5
- an invalid int returns the default

Errors and side effects:
The converter runs once and is not retried on other values.
