# Round 25: Wrap long from imports

Add line_length=None keyword. An integer >=20 wraps a longer comment-free from-import using parentheses, one alias per line indented four spaces, and trailing commas. Default None remains one line. Invalid limits raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add line_length=None keyword. An integer >=20 wraps a longer comment-free from-import using parentheses, one alias per line indented four spaces, and trailing commas. Default None remains one line. Invalid limits raise ValueError.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
