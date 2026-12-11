# Round 7 — allocation-free CSR matvec

Add `int csr_matvec(const Csr *,const double *x,double *y)`. For an otherwise valid CSR, compute `y=A*x` in row-pointer order, overwrite every output row (including zero rows), accept rectangular shapes, reject null or invalid dimensions before writing any output, and never mutate x or A. The operation MUST not silently allocate a dense matrix.