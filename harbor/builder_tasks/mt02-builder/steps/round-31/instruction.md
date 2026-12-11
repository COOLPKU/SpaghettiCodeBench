# Round 31: drop_index cancels a queued index

Add `drop_index(plan, name)`. A queued index with that name is removed and never created; dropping also records the name so a reflected index with that name is not recreated.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- create_index then drop_index for the same name leaves no index.
- Other indexes are unaffected.

Errors and side effects:
No error when the name is only queued.
