# Round 17: Round-trip profile mappings

Provide Profile(samples), Profile.to_mapping(), and Profile.from_mapping() for versioned JSON-compatible profile data in supplied order.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Provide Profile(samples), Profile.to_mapping(), and Profile.from_mapping() for versioned JSON-compatible profile data in supplied order.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
