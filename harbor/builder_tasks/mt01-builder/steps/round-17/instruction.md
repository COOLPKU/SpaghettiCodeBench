Implement this incremental change in the existing constraint_compare package.

Use name_normalizer(record.name) only for lookup keys, while retaining each original name in callback arguments and output dictionaries. Normalization applies independently to reflected and metadata records.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
