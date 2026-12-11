Implement this incremental change in the existing constraint_compare package.

If callback returns any value other than the singleton True, False, or None, raise ConstraintCompareError with a message naming the callback return contract. Do not emit partial changes.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
