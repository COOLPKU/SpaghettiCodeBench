# Round 2: Register descriptors in order

Add `LanguageRegistry` with `register(descriptor)` returning the registered descriptor, `descriptors()` returning a tuple in registration order, and `__len__` returning the number of registered languages. `register` rejects anything that is not a `LanguageDescriptor` with `RegistrationError` and leaves the registry unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- registry = LanguageRegistry(); registry.register(LanguageDescriptor("alpha", "*.a"))
- registry.descriptors() -> (first, second) in registration order
- len(registry) -> 2
- registry.register("alpha") raises RegistrationError and len(registry) stays 0

Errors and side effects:
- Registering a non-descriptor object raises RegistrationError before any mutation.
- Successful registration only appends in memory; no files or caches are created.
