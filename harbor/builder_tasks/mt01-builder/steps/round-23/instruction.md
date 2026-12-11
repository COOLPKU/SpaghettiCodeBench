Implement this incremental change in the existing constraint_compare package.

In SQLite SQL comparison, remove -- comments through the newline or end of input when outside quoted literals. Comment text and its surrounding formatting do not affect equivalence.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
