# Round 22: Select stacks containing a frame

Profile.stacks_containing(name) returns matching original records in original order.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Profile.stacks_containing(name) returns matching original records in original order.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
