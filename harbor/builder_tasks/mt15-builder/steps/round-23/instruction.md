# Round 23: Classify known first-party imports

Add first_party=() keyword. When nonempty, sort known first-party root names and relative imports after other imports. Preserve lexical order inside sections. No blank separator is added until group=True is used.

Preserve all earlier published behavior. Implement this in the product namespace `importtidy`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Add first_party=() keyword. When nonempty, sort known first-party root names and relative imports after other imports. Preserve lexical order inside sections. No blank separator is added until group=True is used.

Errors and side effects:
- Unsupported input shapes in the current bounded domain raise ValueError before modification. Explicit unsupported-preservation rounds return those constructs byte-for-byte. Source text is never executed.
- All sorting is lexical; callers are responsible for import-order side effects.
