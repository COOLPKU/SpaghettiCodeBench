Implement this incremental change in the existing constraint_compare package.

Treat equivalent finite decimal integer/real spellings as the same numeric token in SQLite comparison, including a trailing fractional zero where no value changes.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
