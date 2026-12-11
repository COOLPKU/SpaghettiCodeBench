# Round 7: Reject blank language patterns

`register` must validate declared patterns before the duplicate check: every pattern must be a non-blank string, otherwise `RegistrationError` is raised and nothing is stored. `patterns=None` stays valid metadata and keeps matching nothing.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- for pattern in ("", "   "): register(LanguageDescriptor("bad", pattern)) raises RegistrationError
- register(LanguageDescriptor("plain", None)); find("plain").patterns -> ()
- register(LanguageDescriptor("txt", "*.txt")); find("txt").matches("a.txt") -> True

Errors and side effects:
- Pattern validation happens before insertion, so a rejected descriptor never appears in `descriptors()`.
- A patternless descriptor remains registrable and never matches.
