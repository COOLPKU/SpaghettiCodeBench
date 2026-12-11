Implement this incremental change in the existing constraint_compare package.

After normalization, reject two records in either source that share one (schema, table, normalized_name) key with ConstraintCompareError. Never silently overwrite a record after normalization.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
