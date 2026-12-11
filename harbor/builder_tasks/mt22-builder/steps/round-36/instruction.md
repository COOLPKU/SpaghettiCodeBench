# Round 36: Predicate removal

`registry.remove_if(predicate)` removes every matching task, returns them in registration order and leaves non-matching order intact.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- removing team=ops returns ['a', 'c'] and leaves ['b']
- a predicate matching nothing returns an empty list

Errors and side effects:
- Removed tasks are returned after the registry is updated.
