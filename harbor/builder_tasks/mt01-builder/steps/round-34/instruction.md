Implement this incremental change in the existing constraint_compare package.

Canonicalize decimal integer tokens by numeric value so leading zeroes do not change SQLite predicate equivalence; do not modify quoted or string contents.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
