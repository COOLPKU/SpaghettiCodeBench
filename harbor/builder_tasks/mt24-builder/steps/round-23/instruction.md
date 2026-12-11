# Round 23: Replace a processor registration

Add `replace(processor)` validating the descriptor exactly like `register`, replacing the case-insensitively matching entry in place (or appending when the name is new) and returning the previous descriptor or None. Invalid replacements leave the registrations untouched.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- replace(ProcessorDescriptor("FIRST", new_fn)) returns the old "first" descriptor
- descriptors() keeps the replacement first
- apply("a") now uses the new callable
- replace(ProcessorDescriptor("second", None)) raises RegistrationError and keeps the old one

Errors and side effects:
- Validation precedes mutation, so a rejected replacement cannot change the chain.
- A new name appends and returns None.
