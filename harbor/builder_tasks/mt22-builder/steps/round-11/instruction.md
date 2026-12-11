# Round 11: Registry selection by predicate

`registry.select(predicate)` returns the tasks satisfying `predicate` in registration order without mutating the registry.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- selecting names != 'alpha' yields ['beta', 'gamma'] in registration order
- the registry still contains three tasks

Errors and side effects:
- Selection never removes tasks.
- The predicate is called once per registered task.
