# Round 41: Final registry report integration

`schedule_report(registry, after)` reports `count`, per-kind counts (`one_shot`, `interval`, `cron`), `repeating`, sorted distinct label keys, the `next` ISO mapping and the number of `overdue` tasks (no future run and an anchor at or before `after`).

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a four-task registry reports one_shot=2, interval=1, cron=1, repeating=2
- labels are ['env', 'team'] and overdue is 1 for the consumed one-shot

Errors and side effects:
- Kind counts always sum to `count`; `repeating` is interval plus cron.
- A task is overdue only when no future run exists and its anchor is not after `after`.
