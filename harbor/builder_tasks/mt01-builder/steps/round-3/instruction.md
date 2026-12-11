Implement this incremental change in the existing constraint_compare package.

For one reflected and one metadata record with the same schema, table, and name, return no change when sql strings are exactly equal. Matching must be scoped by schema and table, not by name alone.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
