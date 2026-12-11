# Round 37: Choose a preferred language when loading a file

Add keyword-only `preferred=None` to `Workspace.load`, forwarded to `for_filename`. With overlapping patterns a load without a preference raises `RegistrationError`; a preference selects the named language; a preference that does not match raises `RegistrationError`.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two "*.m" languages: load("a.m") raises RegistrationError
- load("a.m", preferred="SECOND") -> "second:x"
- load("a.m", preferred="missing") raises RegistrationError

Errors and side effects:
- Ambiguous and unknown preferences raise before reading the file.
- A failed preference never caches a model.
