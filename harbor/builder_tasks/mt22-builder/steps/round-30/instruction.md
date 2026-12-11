# Round 30: Registry upcoming instants

`registry.upcoming(after, count)` merges each task's next instants into one list of `(datetime, task_name)` pairs ordered by time then name, truncated to `count`. Invalid counts raise ValueError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two tasks at 09:00 are ordered 'a' then 'b', then the 09:30 interval slot
- count=0 raises ValueError

Errors and side effects:
- The list is truncated after sorting, so equal times tie-break by task name.
