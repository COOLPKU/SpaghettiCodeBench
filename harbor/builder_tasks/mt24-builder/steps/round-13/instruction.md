# Round 13: Register several languages atomically

Add `register_all(descriptors)` accepting an iterable of `LanguageDescriptor` and returning None. Validate every entry like `register` and reject case-insensitive duplicates within the batch or against existing registrations with `RegistrationError` before inserting anything. An empty iterable is a successful no-op.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- register_all([new, existing-name]) raises RegistrationError and leaves only the original
- register_all(iter([first, second])) returns None and appends both in order
- register_all([x, X]) raises RegistrationError and registers neither
- register_all([]) returns None

Errors and side effects:
- Validation completes before the first insertion, so a failed batch leaves the registry untouched.
- Descriptor objects are stored by identity in input order.
