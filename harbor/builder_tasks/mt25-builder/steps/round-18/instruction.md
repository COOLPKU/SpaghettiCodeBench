# Round 18: Selection offset

Implement this behavior in the localtrack package:

Add target_offset=0. After all filters and ordering, skip exactly target_offset entries; reject negative or non-integer values before side effects.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
