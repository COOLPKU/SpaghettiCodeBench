# Round 22: Unregister a processor

Add `unregister(name)` to `ProcessorRegistry` removing and returning the case-insensitively matching descriptor, or returning None when absent. A non-string name raises `RegistrationError`. Remaining processors keep their order and the chain applies only what is still registered.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- unregister("UPPER") returns the "upper" descriptor
- a repeated unregister("upper") returns None
- applying the chain afterwards runs only the remaining processor
- unregister(5) raises RegistrationError

Errors and side effects:
- Invalid names raise before any removal.
- Removal only affects the named descriptor.
