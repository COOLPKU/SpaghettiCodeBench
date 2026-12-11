# Round 5: Ordered registry registration

`ScheduleRegistry` stores tasks in registration order. `add(task)` returns the task, rejects non-task values with TypeError and duplicate names with ValueError, and `len(registry)`/`registry.tasks` expose the registered tasks.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- adding beta then alpha yields names ['beta', 'alpha']
- a duplicate task name raises ValueError

Errors and side effects:
- TypeError for values that are not ScheduledTask instances.
- ValueError for a name already registered; the registry is unchanged.
