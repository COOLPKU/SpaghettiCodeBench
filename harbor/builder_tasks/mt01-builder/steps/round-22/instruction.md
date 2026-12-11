Implement this incremental change in the existing constraint_compare package.

Treat balanced parentheses surrounding the entire predicate as redundant in SQLite SQL comparison, without stripping parentheses that only surround one operand or change boolean grouping.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
