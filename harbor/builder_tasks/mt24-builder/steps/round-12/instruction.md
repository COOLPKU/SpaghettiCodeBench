# Round 12: Choose case sensitivity for filename matching

Add keyword-only `case_sensitive=None` to `candidates` and `for_filename`. `None` keeps host-native `fnmatch` behavior; `True` uses `fnmatchcase`; `False` casefolds both filename and each pattern before `fnmatchcase`. A value that is neither None nor a bool raises `TypeError` before any matching happens.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- pattern "*.TXT": candidates("a.txt") -> () by default on Linux
- candidates("a.txt", case_sensitive=False) -> (descriptor,)
- candidates("A.TXT", case_sensitive=True) -> (descriptor,)
- candidates("a.txt", case_sensitive=1) raises TypeError

Errors and side effects:
- The option is validated before matching, so invalid values never influence results.
- Priority ordering and registration-order ties are unaffected by the case policy.
