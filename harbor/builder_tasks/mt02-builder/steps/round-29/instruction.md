# Round 29: Queued create_index is applied

Add `create_index(plan, name, columns)` queueing an index request. During apply, queued requests are created on the rebuilt table in addition to reflected indexes.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- create_index(plan, "ix_n", ["n"]) adds ix_n to items.
- Reflected indexes are still present.

Errors and side effects:
Column existence is not checked yet.
