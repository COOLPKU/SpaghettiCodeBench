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
