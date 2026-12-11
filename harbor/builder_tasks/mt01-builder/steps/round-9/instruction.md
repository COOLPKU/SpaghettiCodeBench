Implement this incremental change in the existing constraint_compare package.

Reject duplicate (schema, table, name) keys within either reflected or metadata input with ConstraintCompareError. Do not overwrite records in a dictionary and do not apply normalization yet.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
