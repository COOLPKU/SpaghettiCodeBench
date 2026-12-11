Implement this incremental change in the existing constraint_compare package.

Within a double-quoted identifier, SQL doubled quotes ("") represent one identifier quote and must canonicalize to the corresponding identifier content; they must not terminate the token early.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
