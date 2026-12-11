# Round 22: Read JSON array manifests

Implement this behavior in the localtrack package:

With manifest_format='json' and no key, require a UTF-8 JSON array of strings and use it as target paths; malformed JSON, non-array roots, and non-string entries raise before side effects.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
