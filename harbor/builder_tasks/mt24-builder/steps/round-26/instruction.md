# Round 26: Cache built models per language and text

Give `LanguageRegistry` a model cache: `build(name, text)` returns the identical object for a repeated case-insensitive language name and identical text, and calls the parser once. Different text builds a separate model and calls the parser again.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- first = build("jsonish", "one"); build("JSONISH", "one") is first
- the counting parser saw exactly ["one"]
- build("jsonish", "two") is a different object

Errors and side effects:
- Failed lookups are not cached.
- The cache is per registry instance and never shared globally.
