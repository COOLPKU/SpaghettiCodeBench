Implement this incremental change in the existing constraint_compare package.

For matched records whose SQL differs under the currently exact policy, return two results in order: drop the reflected record, then add the metadata record. Do not emit a change action or lose either original SQL.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
