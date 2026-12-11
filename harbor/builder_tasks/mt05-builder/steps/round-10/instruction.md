# Round 10: Aggregate partial method matches

When sibling routes share a path but none accepts the request method, Router must emit one 405 whose Allow header is the sorted union of their methods.
