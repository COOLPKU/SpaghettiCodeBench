# Round 24: Register processors atomically

Add `register_all(processors)` accepting an iterable of `ProcessorDescriptor` and returning None. Validate every entry like `register` and reject case-insensitive duplicates within the batch or against existing registrations with `RegistrationError` before inserting anything. An empty iterable is a successful no-op.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a batch whose second entry duplicates an existing name raises RegistrationError and adds nothing
- a batch with a None callable raises RegistrationError and adds nothing
- register_all(iter([first, second])) returns None and appends both

Errors and side effects:
- Validation completes before the first append.
- Descriptor identity and input order are preserved.
