# Round 14: Return an already true wait_for predicate

Add async Condition.wait_for(predicate, timeout=None). It calls the zero-argument predicate first; when the result is truthy it returns that value immediately without registering a waiter.

Preserve all earlier published behavior. Implement this in the product namespace `waiters`. Use only the Python standard library; do not import the original upstream product.

Examples:
- await condition.wait_for(lambda: 4) == 4
- waiter_count stays 0

Errors and side effects:
Notifications affect only pending waiters; completed wait tasks do not resume again.
