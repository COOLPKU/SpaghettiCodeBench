# Round 32: Decode one JSON document

Add `read_json(path, *, encoding=None)` loading one complete JSON document through the text stream using `json.load`. Invalid JSON propagates `json.JSONDecodeError`; empty input is invalid.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_json('data.json') == {'a': [1, 2]}`.
- `root.read_json('bad.json')` raises `json.JSONDecodeError`.

Errors and side effects:
Read-only single-document decode; no JSONL behavior is implied.
