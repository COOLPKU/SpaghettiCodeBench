# Round 39: Report which language owns each workspace file

Add `classify(*, preferred=None, case_sensitive=None)` returning a dict from each listed path to the name of the language that `for_filename` resolves for it, in sorted path order. Ambiguous resolution raises `RegistrationError` naming the path; the preference and case policy are forwarded to resolution.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a.txt -> "text", b.md -> "markdown", c.data omitted
- adding a second "*.md" language makes classify() raise RegistrationError
- classify(preferred="markdown") -> {"a.txt": "text", "b.md": "markdown"}

Errors and side effects:
- classify never parses or reads file contents.
- Ambiguity raises instead of silently choosing a language.
