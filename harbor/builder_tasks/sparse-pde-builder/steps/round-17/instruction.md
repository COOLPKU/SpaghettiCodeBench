# Round 17 — one-dimensional diffusion

Add `Csr *diffusion_1d(size_t n,double h)`. Assemble the interior negative-Laplacian tridiagonal operator with diagonal `2/h^2` and neighbor `-1/h^2`, omitting nonexistent neighbors. Require finite positive h and finite representable coefficient; n=0 is valid. Return canonical CSR without dense storage and reject invalid/overflowing input.