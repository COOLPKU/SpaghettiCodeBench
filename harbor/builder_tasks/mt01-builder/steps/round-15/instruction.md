Implement this incremental change in the existing constraint_compare package.

compare_checks must be exactly True, exactly False, or callable. Reject integers, strings, and other objects with ConstraintCompareError before iterating records; bool values are not treated as callbacks.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
