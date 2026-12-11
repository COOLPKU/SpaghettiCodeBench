Implement this incremental change in the existing constraint_compare package.

In SQLite comparison, normalize != and <> as the same inequality operator outside literals.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
