# Round 32: Cache loaded workspace models

Cache workspace models per relative path: a repeated `load(relative)` returns the identical object and does not read or parse the file again, even after the file content changes. Different paths keep separate cached models.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- first = load("a.txt"); load("a.txt") is first
- the counting parser saw ["one"] only
- after rewriting a.txt the cached object is still returned

Errors and side effects:
- No filesystem read happens on a cache hit.
- Failed loads are not cached.
