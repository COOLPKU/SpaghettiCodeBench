Implement this incremental change in the existing constraint_compare package.

Accept name_normalizer=None or a callable. Validate this option before comparison; a non-callable non-None value raises ConstraintCompareError. With None, exact names remain the matching keys.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
