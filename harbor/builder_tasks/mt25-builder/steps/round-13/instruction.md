# Round 13: Maximum byte filter

Implement this behavior in the localtrack package:

Add max_bytes=None. Retain regular files with size <= max_bytes; reject negative or non-integer (including bool) values before side effects. None disables filtering.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
