Implement this incremental change in the existing constraint_compare package.

In SQLite comparison, treat double-quoted identifier tokens as identifiers whose outer quotes do not distinguish equivalent SQL; preserve their contents and distinguish them from string literals.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
