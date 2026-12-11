# Round 31: Report next run instants

`schedule_report(registry, after=None)` includes a `next` mapping from task name to the ISO 8601 string of its next run, or None when the schedule is exhausted. Without `after` the mapping is empty; a non-datetime `after` raises TypeError.

Preserve all earlier published behavior. Implement this in the product namespace `skedlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- report["next"]["a"] == "2024-05-06T09:00:00"
- an exhausted one-shot renders None

Errors and side effects:
- ISO strings come from datetime.isoformat() on the explicit results.
- Omitting `after` keeps the earlier count-only shape with an empty next map.
