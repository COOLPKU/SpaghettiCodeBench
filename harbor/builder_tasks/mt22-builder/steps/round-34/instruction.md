# Round 34: Trigger kind property

`task.kind` returns the string `one-shot`, `interval` or `cron` according to which trigger field is set.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- a record without interval or cron reports 'one-shot'
- an interval record reports 'interval' and a cron record reports 'cron'

Errors and side effects:
- The property derives from the stored trigger fields; it is never supplied by the caller.
- No error path for a validated record.
