Implement this incremental change in the existing constraint_compare package.

In the SQLite SQL path, ignore whitespace between tokens while preserving whitespace inside single-quoted and double-quoted string literals. Tokenization must not alter the records' stored sql.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
