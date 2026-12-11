# Round 12: Merge two registries keeping first duplicates

`merge_schedules(left, right)` returns a new registry containing left tasks then right tasks; when both define the same task name the left record wins. Input registries are unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- merging [shared, left-only] with [shared, right-only] yields three tasks
- the merged 'shared' record carries the left labels

Errors and side effects:
- Neither input registry is modified.
- Duplicate names are skipped, not raised.
