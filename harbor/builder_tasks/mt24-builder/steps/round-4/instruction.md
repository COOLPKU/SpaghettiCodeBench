# Round 4: Register languages with a decorator

Add a module-level decorator factory `language(registry, name, patterns, *, priority=0)` that registers a descriptor whose `parser` is the decorated callable and returns the decorated function unchanged, so it stays directly callable.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- @language(registry, "upper", "*.up")\ndef parse_up(text): return text.upper()
- parse_up("abc") -> "ABC"
- registry.find("upper").parser is parse_up
- registry.find("upper").patterns -> ("*.up",)

Errors and side effects:
- Decorator errors surface the same RegistrationError as direct registration and leave the function unregistered.
- The decorator does not wrap or copy the function; identity is preserved.
