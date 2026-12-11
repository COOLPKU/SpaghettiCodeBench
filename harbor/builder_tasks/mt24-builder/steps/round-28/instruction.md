# Round 28: Rebuild a cached model on request

Add keyword-only `refresh=False` to `build`. With `refresh=True` the parser always runs and the cache is updated with the new model, so a later ordinary build returns that new object; with `refresh=False` the round 26 caching rules apply unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- first = build("chars", "ab"); refreshed = build("chars", "ab", refresh=True)
- refreshed is a different object but equal to ["a", "b"]
- the parser was called twice
- a later build("chars", "ab") returns refreshed

Errors and side effects:
- A refresh never leaves the stale object cached.
- Parser exceptions during refresh propagate and leave the previous entry intact.
