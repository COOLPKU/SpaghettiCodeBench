# Round 9: List candidate languages for a file

Add `candidates(filename)` returning a tuple of every descriptor whose patterns match, in registration order. No matches yields `()` and is not an error.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- registry.candidates("a.m") -> (first, second) for two "*.m" descriptors
- registry.candidates("a.z") -> (third,) for a "*.z" descriptor
- registry.candidates("a.none") -> ()

Errors and side effects:
- Candidate listing never raises for unmatched files and never mutates the registry.
- Descriptor identities are preserved in the returned tuple.
