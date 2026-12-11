# Round 26: Copy profiles independently

Profile.copy() returns an independent profile whose record list and paths do not alias mutable input containers.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Profile.copy() returns an independent profile whose record list and paths do not alias mutable input containers.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
