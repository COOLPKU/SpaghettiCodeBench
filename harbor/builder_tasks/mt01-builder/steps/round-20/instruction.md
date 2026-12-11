Implement this incremental change in the existing constraint_compare package.

When compare_sql=True and dialect='sqlite', matched SQL is compared through the focused SQL normalizer; when compare_sql=False, exact SQL comparison remains. For non-SQLite dialects, compare_sql=True must retain exact comparison. Callback True/False/None decisions retain priority over SQL comparison.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
