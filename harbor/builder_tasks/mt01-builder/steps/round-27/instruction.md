Implement this incremental change in the existing constraint_compare package.

Normalize == and = as the same equality operator outside literals in SQLite comparison.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
