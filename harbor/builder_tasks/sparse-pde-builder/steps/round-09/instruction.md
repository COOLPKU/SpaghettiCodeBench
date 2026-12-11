# Round 9 — finite vector reductions

Add `int vec_dot(size_t n,const double *a,const double *b,double *out)` and `int vec_norm2(size_t n,const double *a,double *out)`. Compute deterministic Euclidean dot and norm, reject null pointers, negative/impossible lengths, and non-finite inputs without writing outputs, and define the empty-vector result as zero. Do not return NaN as a success signal.