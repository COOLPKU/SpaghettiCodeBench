# Round 10: Unknown reorder diagnostics are sorted and unique

Extend `check_reorder` so the unknown-column error is diagnostic: collect every offending name across all groups, deduplicate it, sort it, and format each name with `repr` in the `CommandError` message exactly once. Unknown-name reporting precedes duplicate reporting.

Preserve all earlier published behavior. Implement this in the product namespace `sqlitebatch`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Groups containing z_missing and a_missing report 'a_missing' before 'z_missing'.
- Repeated z_missing appears once in the message.

Errors and side effects:
CommandError message lists sorted unique names; duplicate names do not trigger the repeats error while unknowns exist.
