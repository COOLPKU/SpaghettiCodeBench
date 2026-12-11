#include "internal.h"

static double inverse_square(double h)
{
    if (!isfinite(h) || h <= 0) return 0;
    double inv = 1 / h;
    double weight = inv * inv;
    return isfinite(weight) ? weight : 0;
}

static void entry(Csr *a, size_t *k, size_t col, double value)
{
    a->col_indices[*k] = col;
    a->values[(*k)++] = value;
}

Csr *diffusion_1d(size_t n, double h)
{
    double w = inverse_square(h);
    if (!w || !isfinite(2 * w) || n > SIZE_MAX / 3) return NULL;
    Csr *a = csr_create(n, n, n ? 3 * n - 2 : 0);
    if (!a) return NULL;
    size_t k = 0;
    for (size_t i = 0; i < n; ++i) {
        if (i) entry(a, &k, i - 1, -w);
        entry(a, &k, i, 2 * w);
        if (i + 1 < n) entry(a, &k, i + 1, -w);
        a->row_ptr[i + 1] = k;
    }
    return a;
}
