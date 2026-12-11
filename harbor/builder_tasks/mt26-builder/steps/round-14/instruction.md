# Round 14: Collect text lines into a list

Add `read_lines(path)` returning `list(iter_lines(path))`. An empty file returns `[]`, and every line retains its original terminator exactly as the iterator produced it.

Preserve all earlier published behavior. Implement this in the product namespace `datashelf`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `root.read_lines('lines.txt') == ['a\n', 'b\n']`.
- `root.read_lines('empty.txt') == []`.

Errors and side effects:
Read-only; all lines are materialized in source order.
