# Round 18: Look up processors by name

Add `find(name)` to `ProcessorRegistry` returning the case-insensitively matching processor descriptor or None. `register` validates the name like a language name and rejects a case-insensitive duplicate with `RegistrationError`, keeping the first processor.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- registry.register(ProcessorDescriptor("Strip", str.strip)); registry.find("strip") is it
- registry.find("missing") -> None
- registering "STRIP" again raises RegistrationError and descriptors() stays length 1

Errors and side effects:
- A duplicate rejection cannot alter the stored descriptor.
- find never invokes the processor function.
