# Round 6: Reject invalid language names

`register` must validate the descriptor name before the duplicate check: a non-string, empty or whitespace-only name raises `RegistrationError` and no descriptor is stored. Valid names keep their given spelling and stay reachable through case-insensitive `find`.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- for name in (None, 7, "", "   "): register(LanguageDescriptor(name, "*.t")) raises RegistrationError
- len(registry) stays 0 after every rejected name
- register(LanguageDescriptor("valid", "*.t")); find("VALID").name -> "valid"

Errors and side effects:
- Name validation runs before any append, so failures cannot leave partial registrations.
- The existing duplicate-name error is unchanged for valid names.
