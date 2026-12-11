Implement this incremental change in the existing constraint_compare package.

A callable callback returning False forces a matched pair to compare equal, even when exact SQL differs. It does not suppress one-sided additions or removals.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
