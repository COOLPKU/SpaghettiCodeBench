# Round 16: Require a trace-preserving map

Add `require_trace_preserving(kraus, tolerance=1e-10)` returning the family unchanged when it is trace preserving and raising `ValueError` otherwise. `require_trace_preserving(dephasing_channel(2))` succeeds; a single non-complete operator raises.

Preserve all earlier published behavior. Implement this in the product namespace `channelkit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- `require_trace_preserving` returns the exact nested list asserted by the round test and rejects the documented invalid input with ValueError.

Errors and side effects:
- Malformed dimensions, shapes, or scalar ranges raise ValueError as stated in the requirement.
- Inputs are never mutated; returned matrices are fresh nested lists.
