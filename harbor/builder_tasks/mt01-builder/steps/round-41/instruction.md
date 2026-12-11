Implement this incremental change in the existing constraint_compare package.

In SQLite SQL comparison, canonicalize NOTNULL with IS NOT NULL as equivalent predicates. Recognize the alias only at token boundaries, not inside quoted words.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
