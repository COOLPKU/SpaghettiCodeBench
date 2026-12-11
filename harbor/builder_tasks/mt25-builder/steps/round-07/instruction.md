# Round 7: Filter by directory prefix

Implement this behavior in the localtrack package:

Add target_prefix=None. When nonempty, retain paths equal to the prefix or below it on a path-component boundary; reject absolute or '..' prefixes before selection.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
