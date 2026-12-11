# Round 39: Summarize many files

Add `file_summaries(paths)` returning `file_summary` mappings in input order, retaining duplicate paths. An empty path list returns `[]`.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `[item['path'] for item in root.file_summaries(['data.txt', 'empty.txt', 'data.txt'])]` preserves that order.
- Duplicate entries have equal summaries.

Errors and side effects:
Read-only ordered batch; no deduplication or caching.
