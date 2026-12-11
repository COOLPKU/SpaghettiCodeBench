Implement this incremental change in the existing constraint_compare package.

Treat .5 and 0.5 as equivalent SQLite numeric constants, including their negative forms when the unary sign is already tokenized separately.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
