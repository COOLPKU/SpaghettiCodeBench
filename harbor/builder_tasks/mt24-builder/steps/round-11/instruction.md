# Round 11: Order languages by priority

Give `priority` a selection meaning: `candidates(filename)` returns matches ordered by descending priority with registration order breaking ties, and `for_filename` returns the unique highest-priority match. Several matches sharing the top priority stay ambiguous. `register` requires `priority` to be an `int` that is not a `bool`, otherwise it raises `RegistrationError` before insertion.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- candidates("x.m") -> (priority 5, priority 1, then the later priority 1 descriptor)
- for_filename("x.m") -> the priority 4 descriptor even though a priority 1 descriptor also matches
- two priority 4 descriptors -> for_filename raises RegistrationError
- register(..., priority=True) raises RegistrationError

Errors and side effects:
- Stable sorting preserves registration order inside one priority level.
- A non-integer or boolean priority is rejected before any insertion.
