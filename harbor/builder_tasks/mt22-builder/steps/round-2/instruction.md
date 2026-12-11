# Round 2: Record validation and defensive copies

`ScheduledTask` validates that `task_name` is a non-empty string and `run_at` is a `datetime`. `labels` and `kwargs` must be dicts, `args` an iterable of positional values; stored containers are copies of the caller's objects.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- ScheduledTask("", run_at=datetime(2024, 5, 6)) raises ValueError
- ScheduledTask("x", run_at="2024-05-06") raises TypeError
- mutating the caller's labels dict does not change the record

Errors and side effects:
- ValueError for a blank task name.
- TypeError for a non-datetime anchor, non-dict labels/kwargs, or string args.
- Stored labels/kwargs/args are copies, so callers cannot mutate a record indirectly.
