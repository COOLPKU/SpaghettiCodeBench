Implement this incremental change in the existing constraint_compare package.

Accept compare_checks=False to skip all matched-pair comparisons while still reporting metadata-only adds and reflected-only drops. compare_checks=True retains exact comparison behavior.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
