# Round 24: Cron fields of a record

`cron_fields(task)` returns `(minutes, hours, weekdays)` as frozensets for a cron task and None for other tasks, using the bounded numeric field parser: minutes 0..59, hours 0..23, weekdays 0..6 with 0 = Monday.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- cron "0,30 9-10 *" yields minutes {0, 30}, hours {9, 10}, weekdays 0..6
- a one-shot record yields None

Errors and side effects:
- Frozensets make the parsed fields immutable to callers.
- ValueError propagates from `parse_cron_field` for malformed or out-of-range fields.
