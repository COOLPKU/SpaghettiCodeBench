#ifndef SPARSE_PDE_H
#define SPARSE_PDE_H

#include <stddef.h>

/* Owned coordinate storage; nnz entries live in the first nnz slots. */
typedef struct {
    size_t rows, cols, nnz, capacity;
    size_t *row, *col;
    double *values;
} Coo;

Coo *coo_create(size_t rows, size_t cols);
void coo_destroy(Coo *a);
int coo_add(Coo *a, long row, long col, double value);
/* 0: stored value written, 1: no stored entry, -1: invalid request. */
int coo_get(const Coo *a, long row, long col, double *out);

#endif
