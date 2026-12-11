# Round 20: Order processor application by priority

Add `ordered()` returning processors sorted by descending priority with registration order breaking ties, and make `apply` follow that order. `register` requires an integer, non-bool `priority`, raising `RegistrationError` otherwise before insertion.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- upper(priority 5) then wrap(priority 1) applied to "ab" -> "[AB]"
- registry.ordered() -> (upper, wrap)
- register(..., priority="2") raises RegistrationError and stores nothing

Errors and side effects:
- Priority validation happens before insertion.
- Stable sorting keeps registration order within equal priorities.
