Implement this incremental change in the existing constraint_compare package.

Every normalizer result must be a non-empty str. Raise ConstraintCompareError for None, empty strings, bytes, numbers, or other values; do not continue with unstable lookup keys.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
