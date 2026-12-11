# Round 7: Registry removal returns the task

`registry.remove(name)` removes the named task, returns it and keeps the remaining registration order. Removing an unknown name raises KeyError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- removing 'beta' returns that record and leaves ['alpha']
- removing 'beta' twice raises KeyError the second time

Errors and side effects:
- A failed removal leaves the registry unchanged.
