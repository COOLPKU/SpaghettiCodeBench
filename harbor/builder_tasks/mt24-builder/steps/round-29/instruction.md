# Round 29: Evict cached models when a language changes

Make registry mutations evict that language's cached models: after `unregister(name)` the language's models are gone, and after `replace(descriptor)` the next build uses the new parser instead of the cached model. Other languages keep their cached models.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- build("old", "data") then replace with a new parser: build again returns the new parser output
- after unregister("old") build("old", "data") raises RegistrationError
- with two cached languages, unregistering one leaves exactly one cached entry

Errors and side effects:
- Eviction happens only for the mutated language name.
- Unrelated cached models remain intact and are not reparsed.
