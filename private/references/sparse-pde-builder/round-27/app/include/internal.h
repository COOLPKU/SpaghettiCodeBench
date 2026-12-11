#ifndef NUMSIM_INTERNAL_H
#define NUMSIM_INTERNAL_H

#include "sparse_pde.h"
#include <float.h>
#include <limits.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

/* Row lookup for a validated CSR row. */
static inline double row_value(const Csr *a, size_t row, size_t col)
{
    size_t lo = a->row_ptr[row], hi = a->row_ptr[row + 1];
    while (lo < hi) {
        size_t mid = lo + (hi - lo) / 2;
        if (a->col_indices[mid] < col) lo = mid + 1;
        else hi = mid;
    }
    return lo < a->row_ptr[row + 1] && a->col_indices[lo] == col ? a->values[lo] : 0;
}

static inline int finite_vector(size_t n, const double *v)
{
    if (n > SIZE_MAX / sizeof(*v) || (n && !v)) return 0;
    for (size_t i = 0; i < n; ++i)
        if (!isfinite(v[i])) return 0;
    return 1;
}

static inline double row_product(const Csr *a, size_t row, const double *x)
{
    double sum = 0;
    for (size_t k = a->row_ptr[row]; k < a->row_ptr[row + 1]; ++k)
        sum += a->values[k] * x[a->col_indices[k]];
    return sum;
}

/* hypotl keeps sums free of spurious overflow from squaring. */
static inline long double vector_norm(size_t n, const double *v)
{
    long double norm = 0;
    for (size_t i = 0; i < n; ++i) norm = hypotl(norm, v[i]);
    return norm;
}

size_t boundary_nx(const BoundarySpec *spec);
size_t boundary_ny(const BoundarySpec *spec);
double boundary_spacing(const BoundarySpec *spec, BoundarySide side);

#endif
