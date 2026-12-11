# Round 16: Deterministic target sorting

Implement this behavior in the localtrack package:

Add sort_targets=False. When true sort selected repository-relative paths lexicographically before later options; false preserves first-seen order.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
