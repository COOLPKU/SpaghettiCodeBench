# Round 8: Declare several patterns per language

Let `LanguageDescriptor.patterns` accept a string, `None`, or a sequence of strings. A sequence keeps its order in `patterns`; `matches` succeeds when any pattern matches. `register` validates every element and rejects blank or non-string elements with `RegistrationError` before registering.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- LanguageDescriptor("text", ["*.txt", "*.text"]).patterns -> ("*.txt", "*.text")
- that descriptor matches "a.text" and "b.txt" but not "c.md"
- register(LanguageDescriptor("bad", ["*.ok", ""])) raises RegistrationError

Errors and side effects:
- Per-element validation happens before insertion; one bad element rejects the whole descriptor.
- String patterns keep their earlier single-pattern behavior exactly.
