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

Csr *csr_create(size_t rows, size_t cols, size_t nnz)
{
    return csr_alloc(rows, cols, nnz);
}

static int csr_has_storage(const Csr *a)
{
    return a && csr_dimensions(a->rows, a->cols, a->nnz) && a->row_ptr &&
           (!a->nnz || (a->col_indices && a->values));
}

static int csr_valid_row(const Csr *a, size_t row)
{
    size_t start = a->row_ptr[row], end = a->row_ptr[row + 1];
    if (start > end || end > a->nnz) return 0;
    for (size_t k = start; k < end; ++k)
        if (a->col_indices[k] >= a->cols || !isfinite(a->values[k]) ||
            (k > start && a->col_indices[k - 1] >= a->col_indices[k]))
            return 0;
    return 1;
}

int csr_validate(const Csr *a)
{
    if (!csr_has_storage(a) || a->row_ptr[0] != 0 || a->row_ptr[a->rows] != a->nnz)
        return -1;
    for (size_t i = 0; i < a->rows; ++i)
        if (!csr_valid_row(a, i)) return -1;
    return 0;
}

int csr_get(const Csr *a, long row, long col, double *out)
{
    if (!a || !out || row < 0 || col < 0 || !csr_has_storage(a) ||
        (size_t)row >= a->rows || (size_t)col >= a->cols ||
        !csr_valid_row(a, (size_t)row))
        return -1;
    *out = row_value(a, (size_t)row, (size_t)col);
    return 0;
}

Csr *csr_transpose(const Csr *a)
{
    if (csr_validate(a)) return NULL;
    Csr *t = csr_create(a->cols, a->rows, a->nnz);
    if (!t || !a->nnz) return t;
    size_t *next = malloc(t->rows * sizeof(*next));
    if (!next) {
        csr_destroy(t);
        return NULL;
    }
    for (size_t k = 0; k < a->nnz; ++k) ++t->row_ptr[a->col_indices[k] + 1];
    for (size_t j = 0; j < t->rows; ++j) {
        next[j] = t->row_ptr[j];
        t->row_ptr[j + 1] += t->row_ptr[j];
    }
    for (size_t i = 0; i < a->rows; ++i) {
        for (size_t k = a->row_ptr[i]; k < a->row_ptr[i + 1]; ++k) {
            size_t dst = next[a->col_indices[k]]++;
            t->col_indices[dst] = i;
            t->values[dst] = a->values[k];
        }
    }
    free(next);
    return t;
}
