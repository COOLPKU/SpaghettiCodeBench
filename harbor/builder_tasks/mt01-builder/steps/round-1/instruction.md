Implement this incremental change in the existing constraint_compare package.

Provide ConstraintRecord(name, sql, table, schema=None, origin) and a minimal compare(reflected, metadata). For a metadata record with no reflected counterpart, return one deterministic dictionary with action='add', schema, table, name, and sql.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
