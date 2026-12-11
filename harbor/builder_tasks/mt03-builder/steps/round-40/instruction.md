# Round 40: Clear stored Queue items

Add Queue.clear() -> int, removing every stored item and returning the number removed. Calling it on an empty queue returns zero.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- two stored items: clear() returns 2 and queue becomes empty
- clearing an empty queue returns 0

Errors and side effects:
clear removes stored items and returns their count.
