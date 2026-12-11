Implement this incremental change in the existing constraint_compare package.

When callback is callable, invoke it for each matched pair as callback(context, reflected_record, metadata_record), passing the actual record objects supplied by the caller and a context exposing schema, table, and dialect. Do not invoke it for one-sided additions/removals.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
