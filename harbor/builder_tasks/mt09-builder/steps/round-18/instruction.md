# Round 18: Round-trip profile JSON

Provide Profile.to_json() and Profile.from_json() with deterministic encoding and validated round trips.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide Profile.to_json() and Profile.from_json() with deterministic encoding and validated round trips.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
