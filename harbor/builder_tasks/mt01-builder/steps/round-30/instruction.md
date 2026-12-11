Implement this incremental change in the existing constraint_compare package.

Treat [amount] as an SQLite identifier equivalent to amount in the SQL token path. Bracket content and closing-bracket escapes remain part of the identifier token.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
