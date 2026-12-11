Implement this incremental change in the existing constraint_compare package.

Sort independent differences by (schema or '', table, name, action-order) with drop before add for the same key. Preserve drop-before-add for replacements and make output independent of input iterable order.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
