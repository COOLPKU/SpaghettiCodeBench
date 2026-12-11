# Round 16: Pick a preferred language among matches

Add keyword-only `preferred=None` to `for_filename`. When given, it must be a string name; the matching descriptor with that case-insensitive name is returned, overriding priority ordering. A preferred name that is not among the matches, or a non-string preference, raises `RegistrationError`. Without `preferred` the round 11 priority and ambiguity rules apply.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two "*.m" descriptors: for_filename("a.m") raises RegistrationError
- for_filename("a.m", preferred="SECOND") returns the descriptor named "Second"
- for_filename("a.m", preferred="other") raises RegistrationError when "other" does not match
- for_filename("a.m", preferred=5) raises RegistrationError

Errors and side effects:
- Preference validation happens before any descriptor is returned.
- Candidate ordering for other calls is unchanged by a preference lookup.
