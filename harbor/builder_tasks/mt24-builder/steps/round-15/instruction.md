# Round 15: Replace a language registration

Add `replace(descriptor)` validating the descriptor exactly like `register`, then replacing the descriptor with the same case-insensitive name in place - or appending when the name is new - and returning the previous descriptor or None. Invalid descriptors leave the existing registration untouched.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- replace(LanguageDescriptor("a", "*.new")) on an existing "A" returns the old descriptor
- descriptors() keeps the replacement at the original index
- replace on an unknown name returns None and appends
- replace(LanguageDescriptor("kept", " ")) raises RegistrationError and keeps the old descriptor

Errors and side effects:
- Validation runs before lookup or mutation, so a rejected replacement cannot touch entries.
- The previous descriptor object is returned, not a copy.
