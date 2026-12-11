# Round 24: Group standard and project imports

Add group=False keyword. With group=True separate stdlib, third-party, first-party sections by one blank line. Bounded stdlib roots are os, sys, ast, io, json, math, pathlib, re, typing, tokenize. Other names are third-party unless first_party marks them. Default output remains unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add group=False keyword. With group=True separate stdlib, third-party, first-party sections by one blank line. Bounded stdlib roots are os, sys, ast, io, json, math, pathlib, re, typing, tokenize. Other names are third-party unless first_party marks them. Default output remains unchanged.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
