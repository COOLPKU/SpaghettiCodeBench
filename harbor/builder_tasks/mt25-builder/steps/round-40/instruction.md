# Round 40: Preflight a total byte budget

Implement this behavior in the localtrack package:

Add max_total_bytes=None. After all selection filters, ordering, pagination, and required-match checks but before preview/report/stage/cache writes, sum selected regular-file sizes; reject non-integer/bool and negative values, and raise if total exceeds the budget. Equality is allowed.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
