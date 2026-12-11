# Round 30 — explicit diagonal preconditioner

Add `int jacobi_precondition(const Csr *A,const double *r,double *z)`, computing z_i=r_i/A_ii. Require square valid A and every finite nonzero diagonal; missing or zero diagonal is an error, not a fallback. Validate vectors before writes, support z==r safely, and preserve A and r.