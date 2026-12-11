Implement this incremental change in the existing constraint_compare package.

Every add and drop result must retain schema (including None), table, name, and source SQL exactly; a replacement must retain each side's own provenance. Result dictionaries may not expose only a name.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
