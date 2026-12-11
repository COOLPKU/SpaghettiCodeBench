Implement this incremental change in the existing constraint_compare package.

Export ConstraintCompareError as the stable validation error. ConstraintRecord.origin must be exactly 'reflected' or 'metadata'; compare must reject a record whose origin disagrees with the iterable in which it appears, rather than silently treating the source as correct. Preserve the records themselves.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
