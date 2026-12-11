# Round 28 — one weighted Jacobi step

Add `int jacobi_step(const Csr *A,const double *b,const double *x,double omega,double *out)`. Compute simultaneously `out_i=x_i+omega*(b_i-(A*x)_i)/A_ii`, requiring square valid A, finite vectors, finite nonzero diagonal, and `0<omega<2`. Support out==x safely, reject invalid input before changing out, and never mutate A or b.