# Round 1: Expose Condition waiter count

Add a read-only Condition.waiter_count property that reports how many waiters are currently pending. A condition created with no waiters reports zero. Because it is a property without a setter, assignment raises AttributeError.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Condition().waiter_count == 0
- Condition().waiter_count = 2 raises AttributeError

Errors and side effects:
waiter_count is read-only; assigning a value raises AttributeError.
