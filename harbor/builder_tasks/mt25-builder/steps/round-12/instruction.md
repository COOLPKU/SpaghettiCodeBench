# Round 12: Minimum byte filter

Implement this behavior in the localtrack package:

Add min_bytes=None. For existing regular files, retain only sizes >= min_bytes; reject negative or non-integer (including bool) values before side effects. Directories and missing targets are unaffected unless another kind filter removes them.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
