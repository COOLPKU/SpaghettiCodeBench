Implement this incremental change in the existing constraint_compare package.

Treat backtick-quoted SQLite identifiers equivalently to their unquoted identifier spelling under the same token rules; retain literal contents and do not confuse backticks with SQL string quotes.

Keep the implementation within the mt01 vertical slice: return comparison records only; do not add migration tooling, database reflection, general SQL parsing, or semantics outside the stated SQLite token rules. Preserve behavior established by prior rounds.
