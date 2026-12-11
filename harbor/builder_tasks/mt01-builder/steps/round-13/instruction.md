Implement this incremental change in the existing constraint_compare package.

A callable callback returning None delegates to the configured normal comparison: equal SQL is unchanged and different SQL is replaced. None must not mean force-different or force-equal.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
