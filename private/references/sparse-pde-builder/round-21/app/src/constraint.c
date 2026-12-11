#include "internal.h"

int csr_apply_dirichlet_row(const Csr *a, size_t k, double value,
                            Csr **out_a, const double *b, double **out_b)
{
    if (!out_a || !out_b || csr_validate(a) || a->rows != a->cols || k >= a->rows ||
        !isfinite(value) || !finite_vector(a->rows, b))
        return -1;
    size_t nnz = 1;
    for (size_t i = 0; i < a->rows; ++i)
        if (i != k) nnz += a->row_ptr[i + 1] - a->row_ptr[i];
    Csr *t = csr_create(a->rows, a->cols, nnz);
    if (!t) return -1;
    double *rhs = malloc(a->rows * sizeof(*rhs));
    if (!rhs) {
        csr_destroy(t);
        return -1;
    }
    memcpy(rhs, b, a->rows * sizeof(*rhs));
    rhs[k] = value;
    size_t dst = 0;
    for (size_t i = 0; i < a->rows; ++i) {
        if (i == k) {
            t->col_indices[dst] = k;
            t->values[dst++] = 1;
        } else {
            for (size_t p = a->row_ptr[i]; p < a->row_ptr[i + 1]; ++p) {
                t->col_indices[dst] = a->col_indices[p];
                t->values[dst++] = a->values[p];
            }
        }
        t->row_ptr[i + 1] = dst;
    }
    *out_a = t;
    *out_b = rhs;
    return 0;
}
