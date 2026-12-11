# Round 25: Build a model through a registered parser

Add `build(name, text)` to `LanguageRegistry`: resolve the descriptor case-insensitively, raise `RegistrationError` for an unknown language or a descriptor without a parser, then return `descriptor.parser(text)`. Nothing is cached yet.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- registry.build("UPPER", "mixed") -> "MIXED" for a parser of str.upper
- registry.build("missing", "text") raises RegistrationError
- registry.build on a pattern-only descriptor raises RegistrationError

Errors and side effects:
- Unknown language and missing parser are distinct RegistrationError paths.
- Parser exceptions propagate unchanged and nothing is stored.
