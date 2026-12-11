#include "internal.h"

static int constrain_row(const Csr *a, size_t k, double value, int eliminate,
                         Csr **out_a, const double *b, double **out_b)
{
    if (!out_a || !out_b || csr_validate(a) || a->rows != a->cols || k >= a->rows ||
        !isfinite(value) || !finite_vector(a->rows, b))
        return -1;
    size_t nnz = 1;
    for (size_t i = 0; i < a->rows; ++i) {
        if (i == k) continue;
        for (size_t p = a->row_ptr[i]; p < a->row_ptr[i + 1]; ++p)
            if (!eliminate || a->col_indices[p] != k) ++nnz;
    }
    Csr *t = csr_create(a->rows, a->cols, nnz);
    if (!t) return -1;
    double *rhs = malloc(a->rows * sizeof(*rhs));
    if (!rhs) {
        csr_destroy(t);
        return -1;
    }
    size_t dst = 0;
    for (size_t i = 0; i < a->rows; ++i) {
        rhs[i] = b[i];
        if (i == k) {
            t->col_indices[dst] = k;
            t->values[dst++] = 1;
            rhs[i] = value;
        } else {
            for (size_t p = a->row_ptr[i]; p < a->row_ptr[i + 1]; ++p) {
                if (eliminate && a->col_indices[p] == k) {
                    rhs[i] -= a->values[p] * value;
                } else {
                    t->col_indices[dst] = a->col_indices[p];
                    t->values[dst++] = a->values[p];
                }
            }
        }
        if (!isfinite(rhs[i])) {
            free(rhs);
            csr_destroy(t);
            return -1;
        }
        t->row_ptr[i + 1] = dst;
    }
    *out_a = t;
    *out_b = rhs;
    return 0;
}

int csr_apply_dirichlet_row(const Csr *a, size_t k, double value,
                            Csr **out_a, const double *b, double **out_b)
{
    return constrain_row(a, k, value, 0, out_a, b, out_b);
}

int csr_apply_dirichlet_eliminate(const Csr *a, size_t k, double value, double tol,
                                  Csr **out_a, const double *b, double **out_b)
{
    int symmetric;
    if (csr_is_symmetric(a, tol, &symmetric) || !symmetric) return -1;
    return constrain_row(a, k, value, 1, out_a, b, out_b);
}
