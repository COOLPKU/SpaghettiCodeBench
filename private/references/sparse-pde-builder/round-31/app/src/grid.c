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

/* Symmetric all-node graph operator; minimum is 3 publicly, 2 when assembling. */
static int poisson_base(size_t nx, size_t ny, double hx, double hy, size_t minimum,
                        const double *source, Csr **out_a, double **out_b)
{
    size_t n;
    double wx = inverse_square(hx), wy = inverse_square(hy);
    if (!out_a || !out_b || nx < minimum || ny < minimum || grid_size(nx, ny, &n) ||
        !wx || !wy || !isfinite(2 * wx + 2 * wy) || !finite_vector(n, source))
        return -1;
    size_t edges = (nx - 1) * ny + (ny - 1) * nx;
    if (edges > (SIZE_MAX - n) / 2) return -1;
    Csr *a = csr_create(n, n, n + 2 * edges);
    if (!a) return -1;
    double *b = calloc(n, sizeof(*b));
    if (!b) {
        csr_destroy(a);
        return -1;
    }
    size_t k = 0;
    for (size_t i = 0; i < nx; ++i) {
        for (size_t j = 0; j < ny; ++j) {
            size_t row = i * ny + j;
            int left = i != 0, right = i + 1 < nx;
            int bottom = j != 0, top = j + 1 < ny;
            if (left) entry(a, &k, row - ny, -wx);
            if (bottom) entry(a, &k, row - 1, -wy);
            entry(a, &k, row, (left + right) * wx + (bottom + top) * wy);
            if (top) entry(a, &k, row + 1, -wy);
            if (right) entry(a, &k, row + ny, -wx);
            a->row_ptr[row + 1] = k;
            if (left && right && bottom && top) b[row] = source[row];
        }
    }
    *out_a = a;
    *out_b = b;
    return 0;
}

int poisson_interior(size_t nx, size_t ny, double hx, double hy,
                     const double *source, Csr **out_a, double **out_b)
{
    return poisson_base(nx, ny, hx, hy, 3, source, out_a, out_b);
}

int poisson_assemble(size_t nx, size_t ny, double x0, double x1, double y0, double y1,
                     const double *source, const BoundarySpec *spec,
                     Csr **out_a, double **out_b)
{
    if (!out_a || !out_b || nx < 2 || ny < 2 || !isfinite(x0) || !isfinite(x1) ||
        !isfinite(y0) || !isfinite(y1) || x0 >= x1 || y0 >= y1)
        return -1;
    double hx = (double)(((long double)x1 - x0) / (long double)(nx - 1));
    double hy = (double)(((long double)y1 - y0) / (long double)(ny - 1));
    if (!isfinite(hx) || !isfinite(hy) || hx <= 0 || hy <= 0) return -1;
    Csr *base = NULL;
    double *b = NULL;
    if (poisson_base(nx, ny, hx, hy, 2, source, &base, &b)) return -1;
    int status = poisson_apply_boundaries(nx, ny, base, b, spec, out_a, out_b);
    free(b);
    csr_destroy(base);
    return status;
}
