# Round 21: Ordered source precedence

Allow source to be a str or a nonempty list/tuple of source names tried left to right; the first source containing the key wins even if its value later fails conversion. Validate every source name, rejecting empty sequences and non-string names with ValueError. Supported names here: query and form.

Preserve all earlier published behavior. Implement this in the product namespace `wsgibound`. Use only the Python standard library; do not import the original upstream product.

Examples:
- source=("query", "form") prefers the query value
- source=("form", "query") prefers the form value

Errors and side effects:
Values from different sources are never merged; invalid source names raise ValueError before lookup.
