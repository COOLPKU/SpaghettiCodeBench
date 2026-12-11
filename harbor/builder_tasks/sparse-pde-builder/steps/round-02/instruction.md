# Round 2 — coordinate accumulation

Extend the existing COO API with `int coo_get(const Coo *, long row, long col, double *out)`. Repeated `coo_add` calls for a coordinate MUST accumulate into one logical entry rather than append a duplicate. `coo_get` returns the accumulated value and a distinct missing-entry result (zero is a valid stored value). Exact cancellation leaves a logical zero that later conversion may omit. Preserve the round-1 atomic validation and ownership rules; do not add CSR conversion yet.

The public C client inserts 2 and -0.5 at (0,1), verifies `coo_get == 1.5` and one logical entry, then cancels it and verifies deterministic zero retrieval.