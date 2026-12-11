Implement this incremental change in the existing constraint_compare package.

When a named reflected record has no metadata counterpart, return one action='drop' dictionary carrying its original schema, table, name, and sql. Keep the R1 add behavior unchanged.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
