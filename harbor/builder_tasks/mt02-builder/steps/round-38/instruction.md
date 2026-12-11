# Round 38: Named CHECK constraints are preserved

Extend rebuild DDL to carry table-level `CONSTRAINT <name> CHECK (<expr>)` clauses whose referenced columns all survive. The parser reads sqlite_master, matches balanced parentheses, and ignores unnamed or column-level CHECKs. A preserved constraint still rejects violating inserts after rebuild.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- A table with `CONSTRAINT ck_n CHECK (n > 0)` still rejects n = -1 after rebuild.
- Existing valid rows are copied unchanged.

Errors and side effects:
Checks referencing removed columns are omitted at this round; the next round rejects that request.
