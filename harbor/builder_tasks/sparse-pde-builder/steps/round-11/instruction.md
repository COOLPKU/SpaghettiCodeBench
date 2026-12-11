# Round 11 — diagonal extraction

Add `int csr_diagonal(const Csr *,double *out)`. For each row, write its diagonal coefficient when present and zero otherwise; rectangular matrices return one value per row. Reject null, malformed CSR, or undersized/invalid output before any partial write. Inputs remain unchanged.