# Round 32: Indexes on dropped columns are pruned

Extend index planning to omit any reflected index whose mapped column list is not fully contained in the final target columns. Indexes on surviving columns are recreated normally.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Dropping `a` removes ix_a but keeps ix_n.
- The rebuilt schema has only the surviving columns.

Errors and side effects:
No error; the affected index is silently omitted as documented.
