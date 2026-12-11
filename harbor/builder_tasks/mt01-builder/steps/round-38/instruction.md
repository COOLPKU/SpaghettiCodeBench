Implement this incremental change in the existing constraint_compare package.

Treat an unquoted unary plus directly before a numeric constant as redundant in SQLite comparison; preserve plus operators in nonnumeric expressions and inside literals.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
