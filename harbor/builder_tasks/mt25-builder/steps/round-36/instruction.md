# Round 36: Report cache-missing status

Implement this behavior in the localtrack package:

Extend status records with cache_missing=true when a clean/changed stage's referenced cache object is absent; preserve status classification and do not repair or mutate during status.

Keep all state inside the supplied repository root. Preserve the previously defined contract and do not add excluded product surfaces.
