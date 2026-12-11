# Round 14: Unregister a language

Add `unregister(name)` removing the descriptor with a case-insensitive name match and returning it, or returning None when absent. A non-string name raises `RegistrationError`. Other descriptors keep their order, and the removed name can be registered again.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- unregister("temp") returns the exact descriptor registered as "Temp"
- a second unregister("temp") returns None
- registry.descriptors() excludes only the removed descriptor
- registering "temp" again with a new pattern succeeds

Errors and side effects:
- A non-string name raises RegistrationError without changing the registry.
- Removal preserves the relative order of the remaining descriptors.
