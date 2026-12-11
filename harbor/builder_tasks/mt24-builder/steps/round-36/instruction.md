# Round 36: Apply processors to loaded workspace models

Extend `Workspace(root, registry, processors=None)` with an optional `ProcessorRegistry`. When given, every freshly parsed model is passed through `processors.apply` before it is cached, so the cache stores the processed model and a cache hit never re-runs processors.

Preserve all earlier published behavior. Implement this in the product namespace `langdesk`. Use only the Python standard library; do not import the original upstream product.

Examples:
- file "  mixed  " with strip(priority 2) then upper(priority 1) loads as "MIXED"
- a second load returns "MIXED" without calling the parser again
- leaving processors out keeps raw parser results

Errors and side effects:
- Processor errors propagate before caching, so no half-processed model is stored.
- Cached models are already processed and are never reprocessed.
