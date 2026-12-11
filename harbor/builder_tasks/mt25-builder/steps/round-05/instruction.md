# Round 5: Deduplicate targets

Implement this behavior in the localtrack package:

Collapse duplicate target paths after normalization while preserving first occurrence order; directory expansion and explicit aliases must not produce duplicate stage records.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
