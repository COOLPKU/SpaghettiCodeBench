# Round 14: Modified-after filter

Implement this behavior in the localtrack package:

Add modified_after=None. For existing files, retain only mtime >= the supplied finite numeric timestamp; reject invalid values before side effects. None disables the filter.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
