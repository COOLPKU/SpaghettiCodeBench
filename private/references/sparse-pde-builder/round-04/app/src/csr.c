#include "internal.h"

void csr_destroy(Csr *a)
{
    if (!a) return;
    free(a->row_ptr);
    free(a->col_indices);
    free(a->values);
    free(a);
}

static int csr_dimensions(size_t rows, size_t cols, size_t nnz)
{
    if (rows > LONG_MAX || cols > LONG_MAX) return 0;
    if (rows > SIZE_MAX / sizeof(size_t) || rows > SIZE_MAX / sizeof(double)) return 0;
    if (cols > SIZE_MAX / sizeof(double) || nnz > SIZE_MAX / sizeof(size_t) ||
        nnz > SIZE_MAX / sizeof(double)) return 0;
    if (!rows || !cols) return nnz == 0;
    if (rows > SIZE_MAX / cols) return 0;
    return nnz <= rows * cols;
}

static Csr *csr_alloc(size_t rows, size_t cols, size_t nnz)
{
    if (!csr_dimensions(rows, cols, nnz)) return NULL;
    Csr *a = calloc(1, sizeof(*a));
    if (!a) return NULL;
    a->rows = rows;
    a->cols = cols;
    a->nnz = nnz;
    a->row_ptr = calloc(rows + 1, sizeof(*a->row_ptr));
    if (nnz) {
        a->col_indices = calloc(nnz, sizeof(*a->col_indices));
        a->values = calloc(nnz, sizeof(*a->values));
    }
    if (!a->row_ptr || (nnz && (!a->col_indices || !a->values))) {
        csr_destroy(a);
        return NULL;
    }
    return a;
}

typedef struct {
    size_t row, col;
    double value;
} Entry;

static int compare_entry(const void *left, const void *right)
{
    const Entry *a = left, *b = right;
    if (a->row != b->row) return a->row < b->row ? -1 : 1;
    return (a->col > b->col) - (a->col < b->col);
}

Csr *coo_to_csr(const Coo *a)
{
    if (!a || a->nnz > a->capacity || a->capacity > SIZE_MAX / sizeof(double) ||
        a->capacity > SIZE_MAX / sizeof(size_t) ||
        (a->capacity && (!a->row || !a->col || !a->values)))
        return NULL;
    size_t nnz = 0;
    for (size_t k = 0; k < a->nnz; ++k) {
        if (a->row[k] >= a->rows || a->col[k] >= a->cols || !isfinite(a->values[k]))
            return NULL;
        if (a->values[k] != 0) ++nnz;
    }
    if (nnz > SIZE_MAX / sizeof(Entry)) return NULL;
    Entry *entries = NULL;
    if (nnz) {
        entries = malloc(nnz * sizeof(*entries));
        if (!entries) return NULL;
    }
    Csr *s = csr_alloc(a->rows, a->cols, nnz);
    if (!s) {
        free(entries);
        return NULL;
    }
    size_t count = 0;
    for (size_t k = 0; k < a->nnz; ++k)
        if (a->values[k] != 0)
            entries[count++] = (Entry){a->row[k], a->col[k], a->values[k]};
    if (nnz > 1) qsort(entries, nnz, sizeof(*entries), compare_entry);
    for (size_t k = 0; k < nnz; ++k) {
        s->col_indices[k] = entries[k].col;
        s->values[k] = entries[k].value;
        ++s->row_ptr[entries[k].row + 1];
    }
    for (size_t i = 0; i < s->rows; ++i) s->row_ptr[i + 1] += s->row_ptr[i];
    free(entries);
    return s;
}
