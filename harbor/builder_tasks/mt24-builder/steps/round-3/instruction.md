# Round 3: Look up languages by name

Add `find(name)` to `LanguageRegistry` returning the registered descriptor whose name matches case-insensitively, or None when absent or when `name` is not a string. Duplicate names are rejected case-insensitively by `register` with `RegistrationError`, keeping the first descriptor unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- registry.register(LanguageDescriptor("Markup", "*.mk"))
- registry.find("markup") -> the same descriptor
- registry.find("other") -> None
- registry.register(LanguageDescriptor("MARKUP", "*.x")) raises RegistrationError

Errors and side effects:
- A duplicate registration raises RegistrationError and leaves the original descriptor in place.
- find never mutates the registry and returns the stored object, not a copy.
