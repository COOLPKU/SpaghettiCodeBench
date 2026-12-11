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

static int grid_size(size_t nx, size_t ny, size_t *n)
{
    if (!nx || !ny || nx > SIZE_MAX / ny) return -1;
    *n = nx * ny;
    return 0;
}

int grid_index(size_t nx, size_t ny, long i, long j, size_t *index)
{
    size_t n;
    if (!index || grid_size(nx, ny, &n) || i < 0 || j < 0 ||
        (size_t)i >= nx || (size_t)j >= ny)
        return -1;
    *index = (size_t)i * ny + (size_t)j;
    return 0;
}

int grid_coords(size_t nx, size_t ny, long index, size_t *i, size_t *j)
{
    size_t n;
    if (!i || !j || i == j || grid_size(nx, ny, &n) || index < 0 || (size_t)index >= n)
        return -1;
    *i = (size_t)index / ny;
    *j = (size_t)index % ny;
    return 0;
}
