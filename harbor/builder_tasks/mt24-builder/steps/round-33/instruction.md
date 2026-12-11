# Round 33: Invalidate cached workspace models

Add `invalidate(relative=None)`: with a relative path evict that entry and return 1, or return 0 when it was not cached; with None evict everything and return the number removed. The next load after eviction reads and parses the file again.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- after load("a.txt"): invalidate("a.txt") -> 1, invalidate("a.txt") -> 0
- rewriting then loading after invalidation returns the new content and calls the parser again
- invalidate() -> 2 after two cached loads, then 0

Errors and side effects:
- Invalidation never reads, parses or deletes files.
- Counts reflect only cached entries.
