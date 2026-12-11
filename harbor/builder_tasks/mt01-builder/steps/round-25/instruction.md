Implement this incremental change in the existing constraint_compare package.

Compare unquoted SQL identifiers and keywords case-insensitively in the SQLite token path. Preserve the case of quoted identifiers and string literals.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
