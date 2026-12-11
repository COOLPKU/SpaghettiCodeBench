# Round 1: Minimal scheduled-task record

`ScheduledTask(task_name, run_at, ...)` stores the task name and the explicit datetime it is anchored on. Omitted `labels`, `args` and `kwargs` default to fresh empty containers for every instance, never shared state.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- ScheduledTask("nightly", run_at=datetime(2024, 5, 6, 1, 30)).labels == {}
- two records never share the default `labels` dict

Errors and side effects:
- No validation yet: any values are stored as given.
- Defaults are created per instance; mutating one record cannot affect another.
