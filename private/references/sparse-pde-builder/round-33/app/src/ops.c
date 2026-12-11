#include "internal.h"


int csr_matvec(const Csr *a, const double *x, double *y)
{
    if (csr_validate(a) || !finite_vector(a->cols, x) || (a->rows && !y) ||
        (a->rows && a->cols && x == y))
        return -1;
    for (size_t i = 0; i < a->rows; ++i) {
        double sum = row_product(a, i, x);
        if (!isfinite(sum)) return -1;
        y[i] = sum;
    }
    return 0;
}

int vec_dot(size_t n, const double *a, const double *b, double *out)
{
    if (!out || !finite_vector(n, a) || !finite_vector(n, b)) return -1;
    long double sum = 0;
    for (size_t i = 0; i < n; ++i) sum += (long double)a[i] * b[i];
    if (!isfinite(sum) || fabsl(sum) > DBL_MAX) return -1;
    *out = (double)sum;
    return 0;
}

int vec_norm2(size_t n, const double *a, double *out)
{
    if (!out || !finite_vector(n, a)) return -1;
    long double norm = vector_norm(n, a);
    if (!isfinite(norm) || norm > DBL_MAX) return -1;
    *out = (double)norm;
    return 0;
}

int csr_residual(const Csr *a, const double *x, const double *b, double *out)
{
    if (csr_validate(a) || !finite_vector(a->cols, x) || !finite_vector(a->rows, b) ||
        (a->rows && !out))
        return -1;
    if (!a->rows) return 0;
    double *r = malloc(a->rows * sizeof(*r));
    if (!r) return -1;
    for (size_t i = 0; i < a->rows; ++i) {
        r[i] = b[i] - row_product(a, i, x);
        if (!isfinite(r[i])) {
            free(r);
            return -1;
        }
    }
    memcpy(out, r, a->rows * sizeof(*r));
    free(r);
    return 0;
}

int relative_l2_residual(size_t n, const double *r, const double *b, double *out)
{
    if (!out || !finite_vector(n, r) || !finite_vector(n, b)) return -1;
    long double bn = vector_norm(n, b), rn = vector_norm(n, r);
    long double q = rn / fmaxl(bn, 1);
    if (!isfinite(bn) || !isfinite(q) || q > DBL_MAX) return -1;
    *out = (double)q;
    return 0;
}

int csr_diagonal(const Csr *a, double *out)
{
    if (csr_validate(a) || (a->rows && !out)) return -1;
    for (size_t i = 0; i < a->rows; ++i)
        out[i] = i < a->cols ? row_value(a, i, i) : 0;
    return 0;
}

int csr_is_symmetric(const Csr *a, double tol, int *out)
{
    if (!out || !isfinite(tol) || tol < 0 || csr_validate(a) || a->rows != a->cols)
        return -1;
    for (size_t i = 0; i < a->rows; ++i) {
        for (size_t k = a->row_ptr[i]; k < a->row_ptr[i + 1]; ++k) {
            long double diff = fabsl((long double)a->values[k] -
                                     row_value(a, a->col_indices[k], i));
            if (diff > tol) {
                *out = 0;
                return 0;
            }
        }
    }
    *out = 1;
    return 0;
}
