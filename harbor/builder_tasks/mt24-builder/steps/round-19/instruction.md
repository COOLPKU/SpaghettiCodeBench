# Round 19: Apply processors in registration order

Add `apply(model)` running every registered processor in registration order, feeding each result into the next, and returning the final value. An empty registry returns the input unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- strip then upper applied to "  mixed Case  " -> "MIXED CASE"
- an empty ProcessorRegistry().apply(marker) returns marker itself

Errors and side effects:
- Processor exceptions propagate unchanged; no partial result is stored.
- apply does not mutate the registry or reorder descriptors.
