# Round 36: Collect JSON Lines records

Add `read_jsonl(path, *, encoding=None)` returning `list(iter_jsonl(...))`, preserving `JSONLDecodeError` diagnostics and record order.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_jsonl('valid.jsonl') == [{'id': 1}, {'id': 2}]`.
- Malformed input raises `JSONLDecodeError`.

Errors and side effects:
Read-only; all records are materialized in physical-line order.
