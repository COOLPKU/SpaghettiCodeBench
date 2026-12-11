#include "sparse_pde.h"
#include <limits.h>
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

Coo *coo_create(size_t rows, size_t cols)
{
    if (rows > LONG_MAX || cols > LONG_MAX) return NULL;
    Coo *a = calloc(1, sizeof(*a));
    if (!a) return NULL;
    a->rows = rows;
    a->cols = cols;
    return a;
}

void coo_destroy(Coo *a)
{
    if (!a) return;
    free(a->row);
    free(a->col);
    free(a->values);
    free(a);
}

static int valid_coordinate(const Coo *a, long row, long col)
{
    return a && row >= 0 && col >= 0 && (size_t)row < a->rows && (size_t)col < a->cols;
}

/* Structural guard so a corrupted object is rejected instead of read. */
static int coo_readable(const Coo *a)
{
    return a->nnz <= a->capacity && a->capacity <= SIZE_MAX / sizeof(*a->values) &&
           a->capacity <= SIZE_MAX / sizeof(*a->row) &&
           (!a->capacity || (a->row && a->col && a->values));
}

static int coo_reserve(Coo *a)
{
    size_t limit = SIZE_MAX / sizeof(*a->values);
    if (limit > SIZE_MAX / sizeof(*a->row)) limit = SIZE_MAX / sizeof(*a->row);
    if (a->capacity >= limit) return -1;
    size_t cap = a->capacity ? (a->capacity > limit / 2 ? limit : 2 * a->capacity) : 4;
    size_t *row = malloc(cap * sizeof(*row));
    size_t *col = malloc(cap * sizeof(*col));
    double *values = malloc(cap * sizeof(*values));
    if (!row || !col || !values) {
        free(row);
        free(col);
        free(values);
        return -1;
    }
    if (a->nnz) {
        memcpy(row, a->row, a->nnz * sizeof(*row));
        memcpy(col, a->col, a->nnz * sizeof(*col));
        memcpy(values, a->values, a->nnz * sizeof(*values));
    }
    free(a->row);
    free(a->col);
    free(a->values);
    a->row = row;
    a->col = col;
    a->values = values;
    a->capacity = cap;
    return 0;
}

static size_t coo_find(const Coo *a, size_t row, size_t col)
{
    for (size_t k = 0; k < a->nnz; ++k)
        if (a->row[k] == row && a->col[k] == col) return k;
    return a->nnz;
}

int coo_get(const Coo *a, long row, long col, double *out)
{
    if (!out || !valid_coordinate(a, row, col) || !coo_readable(a)) return -1;
    size_t k = coo_find(a, (size_t)row, (size_t)col);
    if (k == a->nnz) return 1;
    *out = a->values[k];
    return 0;
}

int coo_add(Coo *a, long row, long col, double value)
{
    if (!valid_coordinate(a, row, col) || !isfinite(value) || !coo_readable(a)) return -1;
    size_t k = coo_find(a, (size_t)row, (size_t)col);
    if (k != a->nnz) {
        double sum = a->values[k] + value;
        if (!isfinite(sum)) return -1;
        a->values[k] = sum;
        return 0;
    }
    if (a->nnz == a->capacity && coo_reserve(a)) return -1;
    a->row[a->nnz] = (size_t)row;
    a->col[a->nnz] = (size_t)col;
    a->values[a->nnz++] = value;
    return 0;
}
