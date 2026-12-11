# Round 6 — CSR lookup

Add `int csr_get(const Csr *, long row,long col,double *out)`. For a valid CSR, search only the selected sorted row and return a stored value or zero for a valid absent coordinate. Return a distinct nonzero error for null/invalid coordinates and never mutate the matrix or output on failure. Empty rows and a stored numerical zero must be handled deterministically.