Implement this incremental change in the existing constraint_compare package.

After tokenization, treat parentheses that surround one complete atomic operand (identifier, literal, or numeric constant) as redundant, while preserving boolean/grouping parentheses around compound expressions.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
