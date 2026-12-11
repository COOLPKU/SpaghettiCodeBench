Implement this incremental change in the existing constraint_compare package.

A callable callback returning True forces a matched replacement (drop reflected, add metadata), even when SQL is equal. Its context, reflected, metadata argument order is fixed.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
